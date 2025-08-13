#!/usr/bin/env python3
"""
Network Optimization Module for Raspberry Pi Network Switch
Applies kernel-level optimizations for high-performance networking
"""

import subprocess
import os
import sys
import logging
from typing import Dict, List, Optional
import yaml

logger = logging.getLogger(__name__)


class NetworkOptimizer:
    """
    Network optimization engine for Raspberry Pi
    Applies kernel parameters and network stack optimizations
    """
    
    def __init__(self, config_path: str = "config/performance.yaml"):
        self.config = self._load_config(config_path)
        self.original_settings = {}
        
    def _load_config(self, config_path: str) -> dict:
        """Load performance configuration"""
        try:
            with open(config_path, 'r') as f:
                return yaml.safe_load(f)
        except FileNotFoundError:
            return self._get_default_config()
    
    def _get_default_config(self) -> dict:
        """Default performance configuration"""
        return {
            'performance': {
                'cpu_governor': 'performance',
                'memory_swappiness': 10,
                'network_optimization': True,
                'interrupt_coalescing': True,
                'tcp_optimizations': {
                    'congestion_control': 'bbr',
                    'window_scaling': True,
                    'selective_ack': True,
                    'timestamps': True,
                    'sack': True,
                    'fack': True,
                    'tcp_nodelay': True,
                    'tcp_fastopen': True
                },
                'buffer_sizes': {
                    'rmem_default': 262144,
                    'rmem_max': 16777216,
                    'wmem_default': 262144,
                    'wmem_max': 16777216,
                    'netdev_max_backlog': 5000
                }
            }
        }
    
    def optimize_system(self) -> bool:
        """Apply all system optimizations"""
        try:
            logger.info("Starting system optimization...")
            
            # Apply CPU optimizations
            self._optimize_cpu()
            
            # Apply memory optimizations
            self._optimize_memory()
            
            # Apply network optimizations
            self._optimize_network()
            
            # Apply kernel parameters
            self._optimize_kernel_parameters()
            
            logger.info("System optimization completed successfully")
            return True
            
        except Exception as e:
            logger.error(f"System optimization failed: {e}")
            return False
    
    def _optimize_cpu(self):
        """Optimize CPU settings for performance"""
        logger.info("Optimizing CPU settings...")
        
        # Set CPU governor to performance
        governor = self.config['performance']['cpu_governor']
        self._set_cpu_governor(governor)
        
        # Disable CPU frequency scaling
        self._disable_cpu_scaling()
        
        # Set CPU affinity for network processes
        self._set_cpu_affinity()
    
    def _optimize_memory(self):
        """Optimize memory settings"""
        logger.info("Optimizing memory settings...")
        
        # Set swappiness
        swappiness = self.config['performance']['memory_swappiness']
        self._set_swappiness(swappiness)
        
        # Optimize memory allocation
        self._optimize_memory_allocation()
    
    def _optimize_network(self):
        """Optimize network stack settings"""
        logger.info("Optimizing network stack...")
        
        if not self.config['performance']['network_optimization']:
            return
        
        # TCP optimizations
        tcp_config = self.config['performance']['tcp_optimizations']
        self._optimize_tcp_stack(tcp_config)
        
        # Network buffer optimizations
        buffer_config = self.config['performance']['buffer_sizes']
        self._optimize_network_buffers(buffer_config)
        
        # Interrupt coalescing
        if self.config['performance']['interrupt_coalescing']:
            self._enable_interrupt_coalescing()
    
    def _optimize_kernel_parameters(self):
        """Apply kernel-level optimizations"""
        logger.info("Applying kernel optimizations...")
        
        # Network-related kernel parameters
        kernel_params = {
            'net.core.rmem_default': 262144,
            'net.core.rmem_max': 16777216,
            'net.core.wmem_default': 262144,
            'net.core.wmem_max': 16777216,
            'net.core.netdev_max_backlog': 5000,
            'net.core.somaxconn': 65535,
            'net.ipv4.tcp_rmem': '4096 87380 16777216',
            'net.ipv4.tcp_wmem': '4096 65536 16777216',
            'net.ipv4.tcp_congestion_control': 'bbr',
            'net.ipv4.tcp_window_scaling': 1,
            'net.ipv4.tcp_timestamps': 1,
            'net.ipv4.tcp_sack': 1,
            'net.ipv4.tcp_fack': 1,
            'net.ipv4.tcp_nodelay': 1,
            'net.ipv4.tcp_fastopen': 3,
            'net.ipv4.tcp_slow_start_after_idle': 0,
            'net.ipv4.tcp_tw_reuse': 1,
            'net.ipv4.ip_local_port_range': '1024 65535',
            'vm.swappiness': 10
        }
        
        for param, value in kernel_params.items():
            self._set_kernel_parameter(param, value)
    
    def _set_cpu_governor(self, governor: str):
        """Set CPU governor"""
        try:
            # Find available governors
            governors = self._get_available_governors()
            
            if governor in governors:
                for cpu in range(self._get_cpu_count()):
                    governor_path = f"/sys/devices/system/cpu/cpu{cpu}/cpufreq/scaling_governor"
                    if os.path.exists(governor_path):
                        with open(governor_path, 'w') as f:
                            f.write(governor)
                logger.info(f"Set CPU governor to {governor}")
            else:
                logger.warning(f"Governor {governor} not available. Available: {governors}")
                
        except Exception as e:
            logger.error(f"Failed to set CPU governor: {e}")
    
    def _get_available_governors(self) -> List[str]:
        """Get available CPU governors"""
        try:
            with open("/sys/devices/system/cpu/cpu0/cpufreq/scaling_available_governors", 'r') as f:
                return f.read().strip().split()
        except:
            return ['powersave', 'performance']
    
    def _get_cpu_count(self) -> int:
        """Get number of CPU cores"""
        try:
            with open("/proc/cpuinfo", 'r') as f:
                return len([line for line in f if line.startswith("processor")])
        except:
            return 4  # Default for Raspberry Pi 4
    
    def _disable_cpu_scaling(self):
        """Disable CPU frequency scaling"""
        try:
            for cpu in range(self._get_cpu_count()):
                scaling_path = f"/sys/devices/system/cpu/cpu{cpu}/cpufreq/scaling_min_freq"
                max_freq_path = f"/sys/devices/system/cpu/cpu{cpu}/cpufreq/scaling_max_freq"
                
                if os.path.exists(scaling_path) and os.path.exists(max_freq_path):
                    with open(max_freq_path, 'r') as f:
                        max_freq = f.read().strip()
                    
                    with open(scaling_path, 'w') as f:
                        f.write(max_freq)
                        
            logger.info("Disabled CPU frequency scaling")
            
        except Exception as e:
            logger.error(f"Failed to disable CPU scaling: {e}")
    
    def _set_cpu_affinity(self):
        """Set CPU affinity for network processes"""
        try:
            # Set affinity for network-related processes
            network_processes = ['irqbalance', 'ksoftirqd']
            
            for proc in network_processes:
                pids = self._find_process_pids(proc)
                for pid in pids:
                    # Set affinity to CPU cores 0 and 1 for network processing
                    self._set_process_affinity(pid, [0, 1])
                    
            logger.info("Set CPU affinity for network processes")
            
        except Exception as e:
            logger.error(f"Failed to set CPU affinity: {e}")
    
    def _set_swappiness(self, value: int):
        """Set memory swappiness"""
        try:
            with open("/proc/sys/vm/swappiness", 'w') as f:
                f.write(str(value))
            logger.info(f"Set swappiness to {value}")
        except Exception as e:
            logger.error(f"Failed to set swappiness: {e}")
    
    def _optimize_memory_allocation(self):
        """Optimize memory allocation settings"""
        try:
            # Set memory allocation policies
            memory_params = {
                'vm.dirty_ratio': 15,
                'vm.dirty_background_ratio': 5,
                'vm.dirty_expire_centisecs': 3000,
                'vm.dirty_writeback_centisecs': 500
            }
            
            for param, value in memory_params.items():
                self._set_kernel_parameter(param, value)
                
            logger.info("Optimized memory allocation settings")
            
        except Exception as e:
            logger.error(f"Failed to optimize memory allocation: {e}")
    
    def _optimize_tcp_stack(self, tcp_config: dict):
        """Optimize TCP stack settings"""
        try:
            # Apply TCP optimizations
            if tcp_config.get('congestion_control'):
                self._set_kernel_parameter('net.ipv4.tcp_congestion_control', 
                                        tcp_config['congestion_control'])
            
            if tcp_config.get('window_scaling'):
                self._set_kernel_parameter('net.ipv4.tcp_window_scaling', 1)
            
            if tcp_config.get('selective_ack'):
                self._set_kernel_parameter('net.ipv4.tcp_sack', 1)
            
            if tcp_config.get('timestamps'):
                self._set_kernel_parameter('net.ipv4.tcp_timestamps', 1)
            
            if tcp_config.get('fack'):
                self._set_kernel_parameter('net.ipv4.tcp_fack', 1)
            
            if tcp_config.get('tcp_nodelay'):
                self._set_kernel_parameter('net.ipv4.tcp_nodelay', 1)
            
            if tcp_config.get('tcp_fastopen'):
                self._set_kernel_parameter('net.ipv4.tcp_fastopen', 3)
            
            logger.info("Optimized TCP stack settings")
            
        except Exception as e:
            logger.error(f"Failed to optimize TCP stack: {e}")
    
    def _optimize_network_buffers(self, buffer_config: dict):
        """Optimize network buffer sizes"""
        try:
            for param, value in buffer_config.items():
                kernel_param = f"net.core.{param}"
                self._set_kernel_parameter(kernel_param, value)
            
            logger.info("Optimized network buffer sizes")
            
        except Exception as e:
            logger.error(f"Failed to optimize network buffers: {e}")
    
    def _enable_interrupt_coalescing(self):
        """Enable interrupt coalescing for network interfaces"""
        try:
            # Find network interfaces
            interfaces = self._get_network_interfaces()
            
            for interface in interfaces:
                # Enable interrupt coalescing
                coalesce_path = f"/sys/class/net/{interface}/device/coalesce"
                if os.path.exists(coalesce_path):
                    self._set_interface_coalescing(interface)
            
            logger.info("Enabled interrupt coalescing")
            
        except Exception as e:
            logger.error(f"Failed to enable interrupt coalescing: {e}")
    
    def _set_kernel_parameter(self, param: str, value):
        """Set kernel parameter"""
        try:
            with open(f"/proc/sys/{param.replace('.', '/')}", 'w') as f:
                f.write(str(value))
        except Exception as e:
            logger.warning(f"Failed to set kernel parameter {param}: {e}")
    
    def _get_network_interfaces(self) -> List[str]:
        """Get list of network interfaces"""
        try:
            with open("/proc/net/dev", 'r') as f:
                lines = f.readlines()[2:]  # Skip header lines
                interfaces = []
                for line in lines:
                    if ':' in line:
                        interface = line.split(':')[0].strip()
                        if interface and interface != 'lo':
                            interfaces.append(interface)
                return interfaces
        except:
            return ['eth0', 'wlan0']
    
    def _set_interface_coalescing(self, interface: str):
        """Set interrupt coalescing for specific interface"""
        try:
            # Set adaptive coalescing
            adaptive_path = f"/sys/class/net/{interface}/device/coalesce/adaptive_rx"
            if os.path.exists(adaptive_path):
                with open(adaptive_path, 'w') as f:
                    f.write('1')
            
            # Set coalescing parameters
            params = {
                'rx_coalesce_usecs': 100,
                'rx_max_coalesced_frames': 10,
                'tx_coalesce_usecs': 100,
                'tx_max_coalesced_frames': 10
            }
            
            for param, value in params.items():
                param_path = f"/sys/class/net/{interface}/device/coalesce/{param}"
                if os.path.exists(param_path):
                    with open(param_path, 'w') as f:
                        f.write(str(value))
                        
        except Exception as e:
            logger.warning(f"Failed to set coalescing for {interface}: {e}")
    
    def _find_process_pids(self, process_name: str) -> List[int]:
        """Find PIDs of processes by name"""
        try:
            result = subprocess.run(['pgrep', process_name], 
                                  capture_output=True, text=True)
            if result.returncode == 0:
                return [int(pid) for pid in result.stdout.strip().split('\n') if pid]
            return []
        except:
            return []
    
    def _set_process_affinity(self, pid: int, cpu_list: List[int]):
        """Set CPU affinity for a process"""
        try:
            import psutil
            process = psutil.Process(pid)
            process.cpu_affinity(cpu_list)
        except Exception as e:
            logger.warning(f"Failed to set affinity for PID {pid}: {e}")
    
    def restore_original_settings(self):
        """Restore original system settings"""
        try:
            logger.info("Restoring original system settings...")
            
            # Restore CPU governor
            self._set_cpu_governor('ondemand')
            
            # Restore swappiness
            self._set_swappiness(60)
            
            # Restore kernel parameters to defaults
            default_params = {
                'net.core.rmem_default': 212992,
                'net.core.rmem_max': 212992,
                'net.core.wmem_default': 212992,
                'net.core.wmem_max': 212992,
                'net.core.netdev_max_backlog': 1000,
                'vm.swappiness': 60
            }
            
            for param, value in default_params.items():
                self._set_kernel_parameter(param, value)
            
            logger.info("Restored original system settings")
            
        except Exception as e:
            logger.error(f"Failed to restore original settings: {e}")
    
    def get_optimization_status(self) -> dict:
        """Get current optimization status"""
        try:
            status = {
                'cpu_governor': self._get_current_governor(),
                'swappiness': self._get_current_swappiness(),
                'tcp_congestion': self._get_current_tcp_congestion(),
                'network_buffers': self._get_current_network_buffers()
            }
            return status
        except Exception as e:
            logger.error(f"Failed to get optimization status: {e}")
            return {}
    
    def _get_current_governor(self) -> str:
        """Get current CPU governor"""
        try:
            with open("/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor", 'r') as f:
                return f.read().strip()
        except:
            return "unknown"
    
    def _get_current_swappiness(self) -> int:
        """Get current swappiness value"""
        try:
            with open("/proc/sys/vm/swappiness", 'r') as f:
                return int(f.read().strip())
        except:
            return 60
    
    def _get_current_tcp_congestion(self) -> str:
        """Get current TCP congestion control"""
        try:
            with open("/proc/sys/net/ipv4/tcp_congestion_control", 'r') as f:
                return f.read().strip()
        except:
            return "unknown"
    
    def _get_current_network_buffers(self) -> dict:
        """Get current network buffer sizes"""
        try:
            buffers = {}
            buffer_params = ['rmem_default', 'rmem_max', 'wmem_default', 'wmem_max']
            
            for param in buffer_params:
                with open(f"/proc/sys/net/core/{param}", 'r') as f:
                    buffers[param] = int(f.read().strip())
            
            return buffers
        except:
            return {}


def main():
    """Main entry point for network optimization"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Network Optimizer for Raspberry Pi')
    parser.add_argument('--config', type=str, default='config/performance.yaml',
                       help='Configuration file path')
    parser.add_argument('--restore', action='store_true',
                       help='Restore original settings')
    parser.add_argument('--status', action='store_true',
                       help='Show current optimization status')
    
    args = parser.parse_args()
    
    optimizer = NetworkOptimizer(args.config)
    
    if args.restore:
        optimizer.restore_original_settings()
    elif args.status:
        status = optimizer.get_optimization_status()
        print("Current Optimization Status:")
        for key, value in status.items():
            print(f"  {key}: {value}")
    else:
        success = optimizer.optimize_system()
        if success:
            print("System optimization completed successfully")
        else:
            print("System optimization failed")
            sys.exit(1)


if __name__ == "__main__":
    main() 