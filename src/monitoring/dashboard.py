#!/usr/bin/env python3
"""
Web Dashboard for Raspberry Pi Network Switch
Real-time monitoring and performance visualization
"""

import asyncio
import json
import time
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import aiohttp
from aiohttp import web
import psutil
import yaml

logger = logging.getLogger(__name__)


class SwitchDashboard:
    """
    Web dashboard for monitoring Raspberry Pi network switch
    Provides real-time metrics and performance visualization
    """
    
    def __init__(self, config_path: str = "config/network.yaml"):
        self.config = self._load_config(config_path)
        self.app = web.Application()
        self.metrics_history = []
        self.node_status = {}
        self.setup_routes()
        
    def _load_config(self, config_path: str) -> dict:
        """Load dashboard configuration"""
        try:
            with open(config_path, 'r') as f:
                return yaml.safe_load(f)
        except FileNotFoundError:
            return self._get_default_config()
    
    def _get_default_config(self) -> dict:
        """Default dashboard configuration"""
        return {
            'dashboard': {
                'host': '0.0.0.0',
                'port': 8080,
                'refresh_interval': 5,
                'metrics_retention': 3600  # 1 hour
            },
            'network': {
                'master_node': '192.168.1.100',
                'nodes': [
                    {'id': 1, 'ip': '192.168.1.101', 'role': 'switch'},
                    {'id': 2, 'ip': '192.168.1.102', 'role': 'switch'},
                    {'id': 3, 'ip': '192.168.1.103', 'role': 'switch'}
                ]
            }
        }
    
    def setup_routes(self):
        """Setup web application routes"""
        # Static files
        self.app.router.add_static('/static', 'static')
        
        # API routes
        self.app.router.add_get('/', self.index_handler)
        self.app.router.add_get('/api/status', self.status_handler)
        self.app.router.add_get('/api/metrics', self.metrics_handler)
        self.app.router.add_get('/api/nodes', self.nodes_handler)
        self.app.router.add_get('/api/performance', self.performance_handler)
        self.app.router.add_post('/api/command', self.command_handler)
        
        # WebSocket for real-time updates
        self.app.router.add_get('/ws', self.websocket_handler)
    
    async def index_handler(self, request):
        """Serve main dashboard page"""
        html_content = self._get_dashboard_html()
        return web.Response(text=html_content, content_type='text/html')
    
    async def status_handler(self, request):
        """API endpoint for switch status"""
        status = await self._get_system_status()
        return web.json_response(status)
    
    async def metrics_handler(self, request):
        """API endpoint for performance metrics"""
        metrics = await self._get_performance_metrics()
        return web.json_response(metrics)
    
    async def nodes_handler(self, request):
        """API endpoint for node information"""
        nodes = await self._get_node_status()
        return web.json_response(nodes)
    
    async def performance_handler(self, request):
        """API endpoint for detailed performance data"""
        performance = await self._get_detailed_performance()
        return web.json_response(performance)
    
    async def command_handler(self, request):
        """API endpoint for switch commands"""
        try:
            data = await request.json()
            command = data.get('command')
            result = await self._execute_command(command, data.get('params', {}))
            return web.json_response({'success': True, 'result': result})
        except Exception as e:
            return web.json_response({'success': False, 'error': str(e)})
    
    async def websocket_handler(self, request):
        """WebSocket handler for real-time updates"""
        ws = web.WebSocketResponse()
        await ws.prepare(request)
        
        try:
            async for msg in ws:
                if msg.type == aiohttp.WSMsgType.TEXT:
                    if msg.data == 'ping':
                        await ws.send_str('pong')
                elif msg.type == aiohttp.WSMsgType.ERROR:
                    logger.error(f'WebSocket error: {ws.exception()}')
        except Exception as e:
            logger.error(f'WebSocket error: {e}')
        finally:
            return ws
    
    async def _get_system_status(self) -> dict:
        """Get overall system status"""
        try:
            # Get system metrics
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            
            # Get network metrics
            network_stats = psutil.net_io_counters()
            
            status = {
                'timestamp': datetime.now().isoformat(),
                'system': {
                    'cpu_percent': cpu_percent,
                    'memory_percent': memory.percent,
                    'memory_used': memory.used,
                    'memory_total': memory.total,
                    'disk_percent': disk.percent,
                    'disk_used': disk.used,
                    'disk_total': disk.total
                },
                'network': {
                    'bytes_sent': network_stats.bytes_sent,
                    'bytes_recv': network_stats.bytes_recv,
                    'packets_sent': network_stats.packets_sent,
                    'packets_recv': network_stats.packets_recv
                },
                'nodes': len(self.node_status),
                'active_nodes': len([n for n in self.node_status.values() if n.get('status') == 'active'])
            }
            
            return status
            
        except Exception as e:
            logger.error(f"Error getting system status: {e}")
            return {'error': str(e)}
    
    async def _get_performance_metrics(self) -> dict:
        """Get performance metrics from all nodes"""
        try:
            metrics = {
                'timestamp': datetime.now().isoformat(),
                'nodes': {},
                'aggregate': {
                    'total_throughput': 0,
                    'total_packets': 0,
                    'average_latency': 0,
                    'packet_loss': 0
                }
            }
            
            # Collect metrics from all nodes
            for node_id, node_info in self.node_status.items():
                if node_info.get('status') == 'active':
                    node_metrics = await self._get_node_metrics(node_id)
                    metrics['nodes'][node_id] = node_metrics
                    
                    # Aggregate metrics
                    if node_metrics:
                        metrics['aggregate']['total_throughput'] += node_metrics.get('throughput', 0)
                        metrics['aggregate']['total_packets'] += node_metrics.get('packets_processed', 0)
            
            # Calculate averages
            active_nodes = len([n for n in metrics['nodes'].values() if n])
            if active_nodes > 0:
                metrics['aggregate']['average_latency'] = sum(
                    n.get('average_latency', 0) for n in metrics['nodes'].values() if n
                ) / active_nodes
                
                metrics['aggregate']['packet_loss'] = sum(
                    n.get('packet_loss', 0) for n in metrics['nodes'].values() if n
                ) / active_nodes
            
            return metrics
            
        except Exception as e:
            logger.error(f"Error getting performance metrics: {e}")
            return {'error': str(e)}
    
    async def _get_node_status(self) -> dict:
        """Get status of all nodes"""
        try:
            nodes = {}
            
            for node_config in self.config['network']['nodes']:
                node_id = node_config['id']
                node_ip = node_config['ip']
                
                # Check node connectivity
                status = await self._check_node_connectivity(node_ip)
                
                nodes[node_id] = {
                    'id': node_id,
                    'ip': node_ip,
                    'role': node_config['role'],
                    'status': status,
                    'last_seen': self.node_status.get(node_id, {}).get('last_seen'),
                    'uptime': self.node_status.get(node_id, {}).get('uptime')
                }
                
                # Update node status
                self.node_status[node_id] = nodes[node_id]
            
            return nodes
            
        except Exception as e:
            logger.error(f"Error getting node status: {e}")
            return {'error': str(e)}
    
    async def _get_detailed_performance(self) -> dict:
        """Get detailed performance analysis"""
        try:
            performance = {
                'timestamp': datetime.now().isoformat(),
                'throughput_analysis': await self._analyze_throughput(),
                'latency_analysis': await self._analyze_latency(),
                'packet_analysis': await self._analyze_packets(),
                'network_health': await self._assess_network_health()
            }
            
            return performance
            
        except Exception as e:
            logger.error(f"Error getting detailed performance: {e}")
            return {'error': str(e)}
    
    async def _get_node_metrics(self, node_id: int) -> Optional[dict]:
        """Get metrics from specific node"""
        try:
            node_config = next(
                (n for n in self.config['network']['nodes'] if n['id'] == node_id),
                None
            )
            
            if not node_config:
                return None
            
            # Query node for metrics
            async with aiohttp.ClientSession() as session:
                url = f"http://{node_config['ip']}:{8080 + node_id}/api/metrics"
                async with session.get(url, timeout=5) as response:
                    if response.status == 200:
                        return await response.json()
                    else:
                        return None
                        
        except Exception as e:
            logger.error(f"Error getting metrics from node {node_id}: {e}")
            return None
    
    async def _check_node_connectivity(self, node_ip: str) -> str:
        """Check if node is reachable"""
        try:
            async with aiohttp.ClientSession() as session:
                url = f"http://{node_ip}:8080/api/status"
                async with session.get(url, timeout=3) as response:
                    if response.status == 200:
                        return 'active'
                    else:
                        return 'inactive'
        except:
            return 'offline'
    
    async def _analyze_throughput(self) -> dict:
        """Analyze throughput patterns"""
        try:
            # Get historical throughput data
            recent_metrics = self.metrics_history[-100:] if self.metrics_history else []
            
            if not recent_metrics:
                return {'current': 0, 'average': 0, 'peak': 0, 'trend': 'stable'}
            
            throughputs = [m.get('aggregate', {}).get('total_throughput', 0) for m in recent_metrics]
            current = throughputs[-1] if throughputs else 0
            average = sum(throughputs) / len(throughputs) if throughputs else 0
            peak = max(throughputs) if throughputs else 0
            
            # Calculate trend
            if len(throughputs) >= 2:
                trend = 'increasing' if throughputs[-1] > throughputs[-2] else 'decreasing'
            else:
                trend = 'stable'
            
            return {
                'current': current,
                'average': average,
                'peak': peak,
                'trend': trend
            }
            
        except Exception as e:
            logger.error(f"Error analyzing throughput: {e}")
            return {'error': str(e)}
    
    async def _analyze_latency(self) -> dict:
        """Analyze latency patterns"""
        try:
            recent_metrics = self.metrics_history[-100:] if self.metrics_history else []
            
            if not recent_metrics:
                return {'current': 0, 'average': 0, 'min': 0, 'max': 0}
            
            latencies = [m.get('aggregate', {}).get('average_latency', 0) for m in recent_metrics]
            current = latencies[-1] if latencies else 0
            average = sum(latencies) / len(latencies) if latencies else 0
            min_latency = min(latencies) if latencies else 0
            max_latency = max(latencies) if latencies else 0
            
            return {
                'current': current,
                'average': average,
                'min': min_latency,
                'max': max_latency
            }
            
        except Exception as e:
            logger.error(f"Error analyzing latency: {e}")
            return {'error': str(e)}
    
    async def _analyze_packets(self) -> dict:
        """Analyze packet statistics"""
        try:
            recent_metrics = self.metrics_history[-100:] if self.metrics_history else []
            
            if not recent_metrics:
                return {'total': 0, 'processed': 0, 'dropped': 0, 'rate': 0}
            
            total_packets = sum(m.get('aggregate', {}).get('total_packets', 0) for m in recent_metrics)
            processed_packets = sum(m.get('aggregate', {}).get('total_packets', 0) for m in recent_metrics)
            dropped_packets = total_packets - processed_packets
            
            # Calculate packet rate (packets per second)
            if len(recent_metrics) > 1:
                time_diff = (recent_metrics[-1]['timestamp'] - recent_metrics[0]['timestamp']).total_seconds()
                packet_rate = processed_packets / time_diff if time_diff > 0 else 0
            else:
                packet_rate = 0
            
            return {
                'total': total_packets,
                'processed': processed_packets,
                'dropped': dropped_packets,
                'rate': packet_rate
            }
            
        except Exception as e:
            logger.error(f"Error analyzing packets: {e}")
            return {'error': str(e)}
    
    async def _assess_network_health(self) -> dict:
        """Assess overall network health"""
        try:
            active_nodes = len([n for n in self.node_status.values() if n.get('status') == 'active'])
            total_nodes = len(self.config['network']['nodes'])
            
            # Calculate health score (0-100)
            connectivity_score = (active_nodes / total_nodes) * 100 if total_nodes > 0 else 0
            
            # Get recent performance metrics
            recent_metrics = self.metrics_history[-10:] if self.metrics_history else []
            
            if recent_metrics:
                avg_latency = sum(m.get('aggregate', {}).get('average_latency', 0) for m in recent_metrics) / len(recent_metrics)
                avg_throughput = sum(m.get('aggregate', {}).get('total_throughput', 0) for m in recent_metrics) / len(recent_metrics)
                
                # Score based on latency (lower is better)
                latency_score = max(0, 100 - (avg_latency * 1000))  # Convert to milliseconds
                
                # Score based on throughput (higher is better)
                throughput_score = min(100, (avg_throughput / 1000000) * 10)  # Normalize to 1Gbps
                
                performance_score = (latency_score + throughput_score) / 2
            else:
                performance_score = 0
            
            overall_health = (connectivity_score + performance_score) / 2
            
            return {
                'overall_score': overall_health,
                'connectivity_score': connectivity_score,
                'performance_score': performance_score,
                'active_nodes': active_nodes,
                'total_nodes': total_nodes,
                'status': 'healthy' if overall_health > 80 else 'degraded' if overall_health > 50 else 'critical'
            }
            
        except Exception as e:
            logger.error(f"Error assessing network health: {e}")
            return {'error': str(e)}
    
    async def _execute_command(self, command: str, params: dict) -> dict:
        """Execute switch command"""
        try:
            if command == 'restart_node':
                node_id = params.get('node_id')
                return await self._restart_node(node_id)
            elif command == 'optimize_network':
                return await self._optimize_network()
            elif command == 'get_logs':
                node_id = params.get('node_id')
                return await self._get_node_logs(node_id)
            else:
                return {'error': f'Unknown command: {command}'}
                
        except Exception as e:
            logger.error(f"Error executing command {command}: {e}")
            return {'error': str(e)}
    
    async def _restart_node(self, node_id: int) -> dict:
        """Restart specific node"""
        try:
            node_config = next(
                (n for n in self.config['network']['nodes'] if n['id'] == node_id),
                None
            )
            
            if not node_config:
                return {'error': f'Node {node_id} not found'}
            
            # Send restart command to node
            async with aiohttp.ClientSession() as session:
                url = f"http://{node_config['ip']}:{8080 + node_id}/api/command"
                data = {'command': 'restart'}
                async with session.post(url, json=data, timeout=10) as response:
                    if response.status == 200:
                        return {'success': True, 'message': f'Node {node_id} restart initiated'}
                    else:
                        return {'error': f'Failed to restart node {node_id}'}
                        
        except Exception as e:
            return {'error': f'Error restarting node {node_id}: {str(e)}'}
    
    async def _optimize_network(self) -> dict:
        """Optimize network settings"""
        try:
            # Apply network optimizations to all nodes
            results = {}
            
            for node_config in self.config['network']['nodes']:
                node_id = node_config['id']
                node_ip = node_config['ip']
                
                async with aiohttp.ClientSession() as session:
                    url = f"http://{node_ip}:{8080 + node_id}/api/command"
                    data = {'command': 'optimize_network'}
                    async with session.post(url, json=data, timeout=30) as response:
                        if response.status == 200:
                            results[node_id] = {'success': True}
                        else:
                            results[node_id] = {'error': f'HTTP {response.status}'}
            
            return {'success': True, 'results': results}
            
        except Exception as e:
            return {'error': f'Error optimizing network: {str(e)}'}
    
    async def _get_node_logs(self, node_id: int) -> dict:
        """Get logs from specific node"""
        try:
            node_config = next(
                (n for n in self.config['network']['nodes'] if n['id'] == node_id),
                None
            )
            
            if not node_config:
                return {'error': f'Node {node_id} not found'}
            
            async with aiohttp.ClientSession() as session:
                url = f"http://{node_config['ip']}:{8080 + node_id}/api/logs"
                async with session.get(url, timeout=10) as response:
                    if response.status == 200:
                        logs = await response.json()
                        return {'success': True, 'logs': logs}
                    else:
                        return {'error': f'Failed to get logs from node {node_id}'}
                        
        except Exception as e:
            return {'error': f'Error getting logs from node {node_id}: {str(e)}'}
    
    def _get_dashboard_html(self) -> str:
        """Generate dashboard HTML"""
        return """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Raspberry Pi Network Switch Dashboard</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            margin: 0;
            padding: 20px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
        }
        .container {
            max-width: 1400px;
            margin: 0 auto;
        }
        .header {
            text-align: center;
            margin-bottom: 30px;
        }
        .header h1 {
            margin: 0;
            font-size: 2.5em;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        }
        .status-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        .status-card {
            background: rgba(255,255,255,0.1);
            border-radius: 10px;
            padding: 20px;
            backdrop-filter: blur(10px);
            border: 1px solid rgba(255,255,255,0.2);
        }
        .status-card h3 {
            margin: 0 0 15px 0;
            color: #fff;
        }
        .metric {
            display: flex;
            justify-content: space-between;
            margin: 10px 0;
            padding: 5px 0;
            border-bottom: 1px solid rgba(255,255,255,0.1);
        }
        .metric-value {
            font-weight: bold;
            color: #4ade80;
        }
        .chart-container {
            background: rgba(255,255,255,0.1);
            border-radius: 10px;
            padding: 20px;
            margin: 20px 0;
            backdrop-filter: blur(10px);
        }
        .chart-container h3 {
            margin: 0 0 20px 0;
            color: #fff;
        }
        .controls {
            display: flex;
            gap: 10px;
            margin: 20px 0;
            flex-wrap: wrap;
        }
        .btn {
            background: rgba(255,255,255,0.2);
            border: none;
            color: white;
            padding: 10px 20px;
            border-radius: 5px;
            cursor: pointer;
            transition: background 0.3s;
        }
        .btn:hover {
            background: rgba(255,255,255,0.3);
        }
        .node-status {
            display: flex;
            align-items: center;
            gap: 10px;
            margin: 5px 0;
        }
        .status-indicator {
            width: 12px;
            height: 12px;
            border-radius: 50%;
        }
        .status-active { background: #4ade80; }
        .status-inactive { background: #fbbf24; }
        .status-offline { background: #ef4444; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🚀 Raspberry Pi Network Switch</h1>
            <p>High-Performance Distributed Networking Dashboard</p>
        </div>
        
        <div class="status-grid">
            <div class="status-card">
                <h3>📊 System Status</h3>
                <div id="system-status">Loading...</div>
            </div>
            
            <div class="status-card">
                <h3>🌐 Network Health</h3>
                <div id="network-health">Loading...</div>
            </div>
            
            <div class="status-card">
                <h3>⚡ Performance</h3>
                <div id="performance-metrics">Loading...</div>
            </div>
            
            <div class="status-card">
                <h3>🖥️ Nodes</h3>
                <div id="node-status">Loading...</div>
            </div>
        </div>
        
        <div class="controls">
            <button class="btn" onclick="refreshData()">🔄 Refresh</button>
            <button class="btn" onclick="optimizeNetwork()">⚡ Optimize Network</button>
            <button class="btn" onclick="showLogs()">📋 View Logs</button>
        </div>
        
        <div class="chart-container">
            <h3>📈 Performance Trends</h3>
            <canvas id="performanceChart" width="400" height="200"></canvas>
        </div>
        
        <div class="chart-container">
            <h3>🌊 Throughput Analysis</h3>
            <canvas id="throughputChart" width="400" height="200"></canvas>
        </div>
    </div>
    
    <script>
        let performanceChart, throughputChart;
        let metricsHistory = [];
        
        // Initialize charts
        function initCharts() {
            const ctx1 = document.getElementById('performanceChart').getContext('2d');
            const ctx2 = document.getElementById('throughputChart').getContext('2d');
            
            performanceChart = new Chart(ctx1, {
                type: 'line',
                data: {
                    labels: [],
                    datasets: [{
                        label: 'Latency (ms)',
                        data: [],
                        borderColor: '#4ade80',
                        backgroundColor: 'rgba(74, 222, 128, 0.1)',
                        tension: 0.4
                    }]
                },
                options: {
                    responsive: true,
                    plugins: {
                        legend: {
                            labels: { color: 'white' }
                        }
                    },
                    scales: {
                        y: {
                            ticks: { color: 'white' }
                        },
                        x: {
                            ticks: { color: 'white' }
                        }
                    }
                }
            });
            
            throughputChart = new Chart(ctx2, {
                type: 'line',
                data: {
                    labels: [],
                    datasets: [{
                        label: 'Throughput (Mbps)',
                        data: [],
                        borderColor: '#3b82f6',
                        backgroundColor: 'rgba(59, 130, 246, 0.1)',
                        tension: 0.4
                    }]
                },
                options: {
                    responsive: true,
                    plugins: {
                        legend: {
                            labels: { color: 'white' }
                        }
                    },
                    scales: {
                        y: {
                            ticks: { color: 'white' }
                        },
                        x: {
                            ticks: { color: 'white' }
                        }
                    }
                }
            });
        }
        
        // Update dashboard data
        async function updateDashboard() {
            try {
                const [status, metrics, nodes, performance] = await Promise.all([
                    fetch('/api/status').then(r => r.json()),
                    fetch('/api/metrics').then(r => r.json()),
                    fetch('/api/nodes').then(r => r.json()),
                    fetch('/api/performance').then(r => r.json())
                ]);
                
                updateSystemStatus(status);
                updateNetworkHealth(performance.network_health);
                updatePerformanceMetrics(metrics);
                updateNodeStatus(nodes);
                updateCharts(metrics);
                
            } catch (error) {
                console.error('Error updating dashboard:', error);
            }
        }
        
        function updateSystemStatus(status) {
            const container = document.getElementById('system-status');
            container.innerHTML = `
                <div class="metric">
                    <span>CPU Usage:</span>
                    <span class="metric-value">${status.system?.cpu_percent?.toFixed(1) || 0}%</span>
                </div>
                <div class="metric">
                    <span>Memory Usage:</span>
                    <span class="metric-value">${status.system?.memory_percent?.toFixed(1) || 0}%</span>
                </div>
                <div class="metric">
                    <span>Active Nodes:</span>
                    <span class="metric-value">${status.active_nodes || 0}/${status.nodes || 0}</span>
                </div>
                <div class="metric">
                    <span>Network Traffic:</span>
                    <span class="metric-value">${formatBytes(status.network?.bytes_sent + status.network?.bytes_recv)}</span>
                </div>
            `;
        }
        
        function updateNetworkHealth(health) {
            const container = document.getElementById('network-health');
            const statusClass = health.status === 'healthy' ? 'status-active' : 
                              health.status === 'degraded' ? 'status-inactive' : 'status-offline';
            
            container.innerHTML = `
                <div class="metric">
                    <span>Overall Health:</span>
                    <span class="metric-value">${health.overall_score?.toFixed(1) || 0}%</span>
                </div>
                <div class="metric">
                    <span>Status:</span>
                    <span class="metric-value ${statusClass}">${health.status || 'unknown'}</span>
                </div>
                <div class="metric">
                    <span>Connectivity:</span>
                    <span class="metric-value">${health.connectivity_score?.toFixed(1) || 0}%</span>
                </div>
                <div class="metric">
                    <span>Performance:</span>
                    <span class="metric-value">${health.performance_score?.toFixed(1) || 0}%</span>
                </div>
            `;
        }
        
        function updatePerformanceMetrics(metrics) {
            const container = document.getElementById('performance-metrics');
            const aggregate = metrics.aggregate || {};
            
            container.innerHTML = `
                <div class="metric">
                    <span>Total Throughput:</span>
                    <span class="metric-value">${formatBytes(aggregate.total_throughput)}/s</span>
                </div>
                <div class="metric">
                    <span>Packets Processed:</span>
                    <span class="metric-value">${aggregate.total_packets?.toLocaleString() || 0}</span>
                </div>
                <div class="metric">
                    <span>Average Latency:</span>
                    <span class="metric-value">${(aggregate.average_latency * 1000).toFixed(2)}ms</span>
                </div>
                <div class="metric">
                    <span>Packet Loss:</span>
                    <span class="metric-value">${aggregate.packet_loss?.toFixed(3) || 0}%</span>
                </div>
            `;
        }
        
        function updateNodeStatus(nodes) {
            const container = document.getElementById('node-status');
            let html = '';
            
            for (const [nodeId, node] of Object.entries(nodes)) {
                const statusClass = node.status === 'active' ? 'status-active' : 
                                  node.status === 'inactive' ? 'status-inactive' : 'status-offline';
                
                html += `
                    <div class="node-status">
                        <div class="status-indicator ${statusClass}"></div>
                        <span>Node ${nodeId} (${node.ip})</span>
                        <span class="metric-value">${node.status}</span>
                    </div>
                `;
            }
            
            container.innerHTML = html;
        }
        
        function updateCharts(metrics) {
            const timestamp = new Date().toLocaleTimeString();
            const latency = metrics.aggregate?.average_latency * 1000 || 0;
            const throughput = metrics.aggregate?.total_throughput / 1000000 || 0;
            
            // Update performance chart
            performanceChart.data.labels.push(timestamp);
            performanceChart.data.datasets[0].data.push(latency);
            
            if (performanceChart.data.labels.length > 20) {
                performanceChart.data.labels.shift();
                performanceChart.data.datasets[0].data.shift();
            }
            
            // Update throughput chart
            throughputChart.data.labels.push(timestamp);
            throughputChart.data.datasets[0].data.push(throughput);
            
            if (throughputChart.data.labels.length > 20) {
                throughputChart.data.labels.shift();
                throughputChart.data.datasets[0].data.shift();
            }
            
            performanceChart.update();
            throughputChart.update();
        }
        
        function formatBytes(bytes) {
            if (bytes === 0) return '0 B';
            const k = 1024;
            const sizes = ['B', 'KB', 'MB', 'GB'];
            const i = Math.floor(Math.log(bytes) / Math.log(k));
            return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
        }
        
        async function optimizeNetwork() {
            try {
                const response = await fetch('/api/command', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ command: 'optimize_network' })
                });
                
                const result = await response.json();
                if (result.success) {
                    alert('Network optimization completed successfully!');
                } else {
                    alert('Network optimization failed: ' + result.error);
                }
            } catch (error) {
                alert('Error optimizing network: ' + error.message);
            }
        }
        
        function refreshData() {
            updateDashboard();
        }
        
        function showLogs() {
            alert('Log viewer feature coming soon!');
        }
        
        // Initialize dashboard
        document.addEventListener('DOMContentLoaded', function() {
            initCharts();
            updateDashboard();
            
            // Update every 5 seconds
            setInterval(updateDashboard, 5000);
        });
    </script>
</body>
</html>
        """
    
    async def start(self):
        """Start the dashboard server"""
        host = self.config['dashboard']['host']
        port = self.config['dashboard']['port']
        
        logger.info(f"Starting dashboard server on {host}:{port}")
        
        runner = web.AppRunner(self.app)
        await runner.setup()
        
        site = web.TCPSite(runner, host, port)
        await site.start()
        
        logger.info(f"Dashboard available at http://{host}:{port}")
        
        # Keep the server running
        try:
            while True:
                await asyncio.sleep(1)
        except KeyboardInterrupt:
            logger.info("Shutting down dashboard server")
        finally:
            await runner.cleanup()


async def main():
    """Main entry point for the dashboard"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Raspberry Pi Network Switch Dashboard')
    parser.add_argument('--config', type=str, default='config/network.yaml',
                       help='Configuration file path')
    
    args = parser.parse_args()
    
    dashboard = SwitchDashboard(args.config)
    await dashboard.start()


if __name__ == "__main__":
    asyncio.run(main()) 