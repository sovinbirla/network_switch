#!/usr/bin/env python3
"""
Raspberry Pi Network Switch Engine
Inspired by NVIDIA's NVLink technology for high-speed networking
"""

import asyncio
import socket
import struct
import time
import logging
import threading
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import json
import yaml

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PacketType(Enum):
    """Packet types for the switch protocol"""
    DATA = 1
    CONTROL = 2
    HEARTBEAT = 3
    ROUTING_UPDATE = 4
    PERFORMANCE_METRIC = 5


@dataclass
class SwitchPacket:
    """Network packet structure for high-speed switching"""
    packet_type: PacketType
    source_id: int
    destination_id: int
    sequence_number: int
    timestamp: float
    payload: bytes
    priority: int = 0
    ttl: int = 64


class SwitchEngine:
    """
    High-performance network switch engine for Raspberry Pi cluster
    Optimized for low-latency, high-throughput packet processing
    """
    
    def __init__(self, node_id: int, config_path: str = "config/network.yaml"):
        self.node_id = node_id
        self.config = self._load_config(config_path)
        self.running = False
        self.packet_queue = asyncio.Queue(maxsize=10000)
        self.routing_table = {}
        self.performance_metrics = {
            'packets_processed': 0,
            'total_throughput': 0,
            'average_latency': 0,
            'packet_loss': 0
        }
        self.connections = {}
        self.lock = threading.Lock()
        
        # Performance optimization settings
        self.buffer_size = 65536
        self.max_connections = 10000
        self.enable_tcp_nodelay = True
        self.enable_tcp_fastopen = True
        
    def _load_config(self, config_path: str) -> dict:
        """Load configuration from YAML file"""
        try:
            with open(config_path, 'r') as f:
                return yaml.safe_load(f)
        except FileNotFoundError:
            logger.warning(f"Config file {config_path} not found, using defaults")
            return self._get_default_config()
    
    def _get_default_config(self) -> dict:
        """Default configuration for optimal performance"""
        return {
            'network': {
                'master_node': '192.168.1.100',
                'nodes': [
                    {'id': 1, 'ip': '192.168.1.101', 'role': 'switch'},
                    {'id': 2, 'ip': '192.168.1.102', 'role': 'switch'},
                    {'id': 3, 'ip': '192.168.1.103', 'role': 'switch'}
                ],
                'performance': {
                    'tcp_congestion': 'bbr',
                    'buffer_size': '16MB',
                    'max_connections': 10000
                }
            }
        }
    
    async def start(self):
        """Start the switch engine"""
        logger.info(f"Starting Switch Engine on Node {self.node_id}")
        self.running = True
        
        # Start all async tasks
        tasks = [
            asyncio.create_task(self._packet_processor()),
            asyncio.create_task(self._heartbeat_sender()),
            asyncio.create_task(self._performance_monitor()),
            asyncio.create_task(self._listen_for_connections())
        ]
        
        try:
            await asyncio.gather(*tasks)
        except Exception as e:
            logger.error(f"Switch engine error: {e}")
            self.running = False
    
    async def _packet_processor(self):
        """Main packet processing loop with high-performance optimizations"""
        logger.info("Starting packet processor")
        
        while self.running:
            try:
                # Process packets with high priority
                packet = await asyncio.wait_for(
                    self.packet_queue.get(), timeout=0.001
                )
                
                start_time = time.perf_counter()
                
                # Process packet based on type
                if packet.packet_type == PacketType.DATA:
                    await self._process_data_packet(packet)
                elif packet.packet_type == PacketType.CONTROL:
                    await self._process_control_packet(packet)
                elif packet.packet_type == PacketType.ROUTING_UPDATE:
                    await self._process_routing_update(packet)
                
                # Update performance metrics
                processing_time = time.perf_counter() - start_time
                self._update_metrics(processing_time)
                
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                logger.error(f"Packet processing error: {e}")
    
    async def _process_data_packet(self, packet: SwitchPacket):
        """Process data packets with optimized routing"""
        try:
            # Check routing table for destination
            if packet.destination_id in self.routing_table:
                route = self.routing_table[packet.destination_id]
                
                # Forward packet to destination
                await self._forward_packet(packet, route)
                
                # Update metrics
                with self.lock:
                    self.performance_metrics['packets_processed'] += 1
                    self.performance_metrics['total_throughput'] += len(packet.payload)
                    
            else:
                # Broadcast to all nodes for unknown destinations
                await self._broadcast_packet(packet)
                
        except Exception as e:
            logger.error(f"Data packet processing error: {e}")
    
    async def _process_control_packet(self, packet: SwitchPacket):
        """Process control packets for switch management"""
        try:
            control_data = json.loads(packet.payload.decode())
            command = control_data.get('command')
            
            if command == 'get_status':
                response = self._get_status_response()
                await self._send_response(packet.source_id, response)
            elif command == 'update_config':
                await self._update_configuration(control_data.get('config', {}))
            elif command == 'performance_query':
                response = self._get_performance_metrics()
                await self._send_response(packet.source_id, response)
                
        except Exception as e:
            logger.error(f"Control packet processing error: {e}")
    
    async def _process_routing_update(self, packet: SwitchPacket):
        """Process routing table updates"""
        try:
            routing_data = json.loads(packet.payload.decode())
            
            with self.lock:
                for route in routing_data.get('routes', []):
                    self.routing_table[route['destination']] = route['next_hop']
                    
            logger.info(f"Updated routing table with {len(routing_data.get('routes', []))} routes")
            
        except Exception as e:
            logger.error(f"Routing update processing error: {e}")
    
    async def _forward_packet(self, packet: SwitchPacket, route: dict):
        """Forward packet to destination with optimized networking"""
        try:
            if route['next_hop'] in self.connections:
                connection = self.connections[route['next_hop']]
                
                # Serialize packet for transmission
                packet_data = self._serialize_packet(packet)
                
                # Send with high priority
                connection.write(packet_data)
                await connection.drain()
                
            else:
                # Establish new connection if needed
                await self._establish_connection(route['next_hop'])
                
        except Exception as e:
            logger.error(f"Packet forwarding error: {e}")
    
    async def _broadcast_packet(self, packet: SwitchPacket):
        """Broadcast packet to all connected nodes"""
        try:
            packet_data = self._serialize_packet(packet)
            
            for node_id, connection in self.connections.items():
                if node_id != packet.source_id:  # Don't send back to source
                    try:
                        connection.write(packet_data)
                        await connection.drain()
                    except Exception as e:
                        logger.warning(f"Failed to broadcast to node {node_id}: {e}")
                        
        except Exception as e:
            logger.error(f"Broadcast error: {e}")
    
    def _serialize_packet(self, packet: SwitchPacket) -> bytes:
        """Serialize packet for network transmission"""
        header = struct.pack(
            '!BBBBIIQIB',
            packet.packet_type.value,
            packet.source_id,
            packet.destination_id,
            packet.priority,
            packet.sequence_number,
            packet.ttl,
            int(packet.timestamp * 1000000),  # Microsecond precision
            len(packet.payload),
            packet.priority
        )
        return header + packet.payload
    
    def _deserialize_packet(self, data: bytes) -> SwitchPacket:
        """Deserialize packet from network data"""
        header_size = 24
        header = data[:header_size]
        payload = data[header_size:]
        
        (packet_type_val, source_id, dest_id, priority, seq_num, 
         ttl, timestamp_us, payload_len, _) = struct.unpack('!BBBBIIQIB', header)
        
        return SwitchPacket(
            packet_type=PacketType(packet_type_val),
            source_id=source_id,
            destination_id=dest_id,
            sequence_number=seq_num,
            timestamp=timestamp_us / 1000000.0,
            payload=payload,
            priority=priority,
            ttl=ttl
        )
    
    async def _listen_for_connections(self):
        """Listen for incoming connections from other nodes"""
        server = await asyncio.start_server(
            self._handle_connection,
            '0.0.0.0',
            8080 + self.node_id,  # Each node gets unique port
            reuse_address=True,
            reuse_port=True
        )
        
        logger.info(f"Listening for connections on port {8080 + self.node_id}")
        
        async with server:
            await server.serve_forever()
    
    async def _handle_connection(self, reader, writer):
        """Handle incoming connection from another node"""
        addr = writer.get_extra_info('peername')
        logger.info(f"New connection from {addr}")
        
        try:
            while self.running:
                # Read packet header first
                header_data = await reader.read(24)
                if not header_data:
                    break
                
                # Read payload based on header
                (_, _, _, _, _, _, _, payload_len, _) = struct.unpack('!BBBBIIQIB', header_data)
                payload_data = await reader.read(payload_len)
                
                # Reconstruct full packet
                packet_data = header_data + payload_data
                packet = self._deserialize_packet(packet_data)
                
                # Add to processing queue
                await self.packet_queue.put(packet)
                
        except Exception as e:
            logger.error(f"Connection handling error: {e}")
        finally:
            writer.close()
            await writer.wait_closed()
    
    async def _heartbeat_sender(self):
        """Send periodic heartbeat to maintain node connectivity"""
        while self.running:
            try:
                heartbeat_packet = SwitchPacket(
                    packet_type=PacketType.HEARTBEAT,
                    source_id=self.node_id,
                    destination_id=0,  # Broadcast
                    sequence_number=0,
                    timestamp=time.time(),
                    payload=json.dumps({
                        'node_id': self.node_id,
                        'timestamp': time.time(),
                        'status': 'healthy'
                    }).encode()
                )
                
                await self.packet_queue.put(heartbeat_packet)
                await asyncio.sleep(1)  # Send heartbeat every second
                
            except Exception as e:
                logger.error(f"Heartbeat error: {e}")
    
    async def _performance_monitor(self):
        """Monitor and report performance metrics"""
        while self.running:
            try:
                # Calculate performance metrics
                with self.lock:
                    metrics = self.performance_metrics.copy()
                
                # Send performance report
                perf_packet = SwitchPacket(
                    packet_type=PacketType.PERFORMANCE_METRIC,
                    source_id=self.node_id,
                    destination_id=0,  # Send to master
                    sequence_number=0,
                    timestamp=time.time(),
                    payload=json.dumps(metrics).encode()
                )
                
                await self.packet_queue.put(perf_packet)
                await asyncio.sleep(5)  # Report every 5 seconds
                
            except Exception as e:
                logger.error(f"Performance monitoring error: {e}")
    
    def _update_metrics(self, processing_time: float):
        """Update performance metrics"""
        with self.lock:
            self.performance_metrics['packets_processed'] += 1
            
            # Update average latency
            current_avg = self.performance_metrics['average_latency']
            packet_count = self.performance_metrics['packets_processed']
            self.performance_metrics['average_latency'] = (
                (current_avg * (packet_count - 1) + processing_time) / packet_count
            )
    
    def _get_status_response(self) -> dict:
        """Get current switch status"""
        return {
            'node_id': self.node_id,
            'status': 'running' if self.running else 'stopped',
            'connections': len(self.connections),
            'queue_size': self.packet_queue.qsize(),
            'routing_table_size': len(self.routing_table)
        }
    
    def _get_performance_metrics(self) -> dict:
        """Get current performance metrics"""
        with self.lock:
            return self.performance_metrics.copy()
    
    async def _update_configuration(self, config: dict):
        """Update switch configuration"""
        logger.info(f"Updating configuration: {config}")
        # Implementation for dynamic configuration updates
        pass
    
    async def _establish_connection(self, node_id: int):
        """Establish connection to another node"""
        try:
            # Find node IP from config
            node_config = next(
                (node for node in self.config['network']['nodes'] if node['id'] == node_id),
                None
            )
            
            if node_config:
                reader, writer = await asyncio.open_connection(
                    node_config['ip'],
                    8080 + node_id
                )
                
                self.connections[node_id] = writer
                logger.info(f"Established connection to node {node_id}")
                
        except Exception as e:
            logger.error(f"Failed to establish connection to node {node_id}: {e}")
    
    async def _send_response(self, destination_id: int, response: dict):
        """Send response to specific node"""
        response_packet = SwitchPacket(
            packet_type=PacketType.CONTROL,
            source_id=self.node_id,
            destination_id=destination_id,
            sequence_number=0,
            timestamp=time.time(),
            payload=json.dumps(response).encode()
        )
        
        await self.packet_queue.put(response_packet)
    
    def stop(self):
        """Stop the switch engine"""
        logger.info("Stopping Switch Engine")
        self.running = False


async def main():
    """Main entry point for the switch engine"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Raspberry Pi Network Switch Engine')
    parser.add_argument('--node-id', type=int, required=True, help='Node ID for this switch')
    parser.add_argument('--config', type=str, default='config/network.yaml', help='Configuration file path')
    
    args = parser.parse_args()
    
    # Create and start switch engine
    switch = SwitchEngine(args.node_id, args.config)
    
    try:
        await switch.start()
    except KeyboardInterrupt:
        logger.info("Received interrupt signal")
    finally:
        switch.stop()


if __name__ == "__main__":
    asyncio.run(main()) 