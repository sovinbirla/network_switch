#!/usr/bin/env python3
"""
LLM-Specific Network Optimizer for Raspberry Pi Network Switch
Extends the base NetworkOptimizer with machine learning optimizations
"""

import os
import sys
import logging
import subprocess
from typing import Dict, List, Optional, Tuple
import yaml
import psutil
import numpy as np

# Import the base optimizer
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from network.optimizer import NetworkOptimizer

logger = logging.getLogger(__name__)


class LLMOptimizer(NetworkOptimizer):
    """
    LLM-specific network optimizer for Raspberry Pi clusters
    Optimizes for distributed machine learning workloads
    """

    def __init__(self, config_path: str = "config/llm_performance.yaml"):
        super().__init__(config_path)
        self.llm_config = self._load_llm_config(config_path)
        self.ml_processes = []

    def _load_llm_config(self, config_path: str) -> dict:
        """Load LLM-specific configuration"""
        try:
            with open(config_path, "r") as f:
                config = yaml.safe_load(f)
                return config.get("llm_optimization", {})
        except FileNotFoundError:
            logger.warning(f"LLM config not found: {config_path}")
            return {}

    def optimize_for_llm(self) -> bool:
        """Apply LLM-specific optimizations"""
        try:
            logger.info("Starting LLM-specific optimization...")

            # Apply base optimizations first
            if not self.optimize_system():
                logger.error("Base optimization failed")
                return False

            # Apply ML-specific optimizations
            self._optimize_ml_memory()
            self._optimize_ml_networking()
            self._optimize_ml_cpu_affinity()
            self._optimize_ml_io()
            self._setup_ml_monitoring()

            logger.info("LLM optimization completed successfully")
            return True

        except Exception as e:
            logger.error(f"LLM optimization failed: {e}")
            return False

    def _optimize_ml_memory(self):
        """Optimize memory for ML workloads"""
        logger.info("Optimizing memory for ML workloads...")

        try:
            # Enable huge pages for large model parameters
            if self.llm_config.get("memory_management", {}).get("huge_pages", False):
                self._enable_huge_pages()

            # Optimize memory allocation for ML
            self._optimize_ml_memory_allocation()

            # Set memory compaction for better fragmentation handling
            self._set_kernel_parameter("vm.compact_memory", 1)

        except Exception as e:
            logger.warning(f"ML memory optimization failed: {e}")

    def _optimize_ml_networking(self):
        """Optimize networking for ML communication patterns"""
        logger.info("Optimizing networking for ML workloads...")

        try:
            # Enhanced buffer sizes for gradient communication
            ml_buffers = self.config.get("performance", {}).get("buffer_sizes", {})
            for param, value in ml_buffers.items():
                kernel_param = f"net.core.{param}"
                self._set_kernel_parameter(kernel_param, value)

            # ML-specific TCP optimizations
            ml_network = self.config.get("performance", {}).get("network_ml", {})
            for param, value in ml_network.items():
                if param.startswith("tcp_"):
                    kernel_param = f"net.ipv4.{param}"
                    self._set_kernel_parameter(kernel_param, value)

            # Optimize for allreduce communication pattern
            self._optimize_allreduce_communication()

        except Exception as e:
            logger.warning(f"ML networking optimization failed: {e}")

    def _optimize_ml_cpu_affinity(self):
        """Set CPU affinity for ML workloads"""
        logger.info("Setting CPU affinity for ML workloads...")

        try:
            cpu_config = self.config.get("performance", {}).get("cpu_affinity", {})

            # Set affinity for ML processes
            ml_cores = cpu_config.get("ml_processes", [2, 3])
            self._set_ml_process_affinity(ml_cores)

            # Set affinity for data loading processes
            data_cores = cpu_config.get("data_loading", [0])
            self._set_data_loading_affinity(data_cores)

        except Exception as e:
            logger.warning(f"ML CPU affinity optimization failed: {e}")

    def _optimize_ml_io(self):
        """Optimize I/O for ML data loading"""
        logger.info("Optimizing I/O for ML workloads...")

        try:
            # File system optimizations
            fs_params = self.config.get("performance", {}).get("kernel_ml", {})
            for param, value in fs_params.items():
                if param.startswith("vm."):
                    self._set_kernel_parameter(param, value)

            # Optimize readahead for sequential data loading
            self._set_kernel_parameter("vm.readahead_kb", 4096)

            # Disable atime updates for better performance
            self._disable_atime_updates()

        except Exception as e:
            logger.warning(f"ML I/O optimization failed: {e}")

    def _setup_ml_monitoring(self):
        """Setup monitoring for ML workloads"""
        logger.info("Setting up ML monitoring...")

        try:
            monitoring_config = self.config.get("llm_monitoring", {})

            if monitoring_config.get("profiling", {}).get("enable_profiling", False):
                self._setup_ml_profiling()

            # Setup metrics collection
            self._setup_ml_metrics()

        except Exception as e:
            logger.warning(f"ML monitoring setup failed: {e}")

    def _enable_huge_pages(self):
        """Enable huge pages for large model parameters"""
        try:
            # Check if huge pages are available
            huge_pages_available = self._check_huge_pages_available()

            if huge_pages_available:
                # Set number of huge pages (adjust based on available memory)
                total_memory_gb = psutil.virtual_memory().total / (1024**3)
                huge_pages = max(1, int(total_memory_gb * 0.1))  # 10% of memory

                self._set_kernel_parameter("vm.nr_hugepages", huge_pages)
                logger.info(f"Enabled {huge_pages} huge pages")
            else:
                logger.warning("Huge pages not available on this system")

        except Exception as e:
            logger.warning(f"Failed to enable huge pages: {e}")

    def _check_huge_pages_available(self) -> bool:
        """Check if huge pages are available"""
        try:
            with open("/proc/meminfo", "r") as f:
                content = f.read()
                return "HugePages_Total:" in content
        except:
            return False

    def _optimize_ml_memory_allocation(self):
        """Optimize memory allocation for ML workloads"""
        try:
            # Set memory compaction
            self._set_kernel_parameter("vm.compact_memory", 1)

            # Optimize page clustering
            self._set_kernel_parameter("vm.page_cluster", 0)

            # Set transparent huge pages policy
            self._set_kernel_parameter("vm.transparent_hugepage_enabled", "madvise")

        except Exception as e:
            logger.warning(f"ML memory allocation optimization failed: {e}")

    def _optimize_allreduce_communication(self):
        """Optimize for allreduce communication pattern"""
        try:
            # Optimize for ring allreduce
            # Set TCP window size for large gradient transfers
            self._set_kernel_parameter("net.ipv4.tcp_window_scaling", 1)

            # Enable TCP auto-corking for better batching
            self._set_kernel_parameter("net.ipv4.tcp_autocorking", 1)

            # Optimize for bulk data transfer
            self._set_kernel_parameter("net.ipv4.tcp_mtu_probing", 1)

        except Exception as e:
            logger.warning(f"Allreduce optimization failed: {e}")

    def _set_ml_process_affinity(self, cpu_cores: List[int]):
        """Set CPU affinity for ML processes"""
        try:
            # Find ML-related processes
            ml_processes = self._find_ml_processes()

            for proc in ml_processes:
                try:
                    process = psutil.Process(proc.pid)
                    process.cpu_affinity(cpu_cores)
                    logger.debug(
                        f"Set ML process {proc.pid} affinity to cores {cpu_cores}"
                    )
                except Exception as e:
                    logger.debug(f"Failed to set affinity for process {proc.pid}: {e}")

        except Exception as e:
            logger.warning(f"ML process affinity setting failed: {e}")

    def _set_data_loading_affinity(self, cpu_cores: List[int]):
        """Set CPU affinity for data loading processes"""
        try:
            # Find data loading processes
            data_processes = self._find_data_loading_processes()

            for proc in data_processes:
                try:
                    process = psutil.Process(proc.pid)
                    process.cpu_affinity(cpu_cores)
                    logger.debug(
                        f"Set data loading process {proc.pid} affinity to cores {cpu_cores}"
                    )
                except Exception as e:
                    logger.debug(f"Failed to set affinity for process {proc.pid}: {e}")

        except Exception as e:
            logger.warning(f"Data loading affinity setting failed: {e}")

    def _find_ml_processes(self) -> List[psutil.Process]:
        """Find ML-related processes"""
        ml_processes = []

        try:
            for proc in psutil.process_iter(["pid", "name", "cmdline"]):
                try:
                    # Look for common ML process names
                    if any(
                        name in proc.info["name"].lower()
                        for name in [
                            "python",
                            "torch",
                            "tensorflow",
                            "jupyter",
                            "notebook",
                        ]
                    ):
                        ml_processes.append(proc)
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue

        except Exception as e:
            logger.warning(f"Failed to find ML processes: {e}")

        return ml_processes

    def _find_data_loading_processes(self) -> List[psutil.Process]:
        """Find data loading processes"""
        data_processes = []

        try:
            for proc in psutil.process_iter(["pid", "name", "cmdline"]):
                try:
                    # Look for data loading processes
                    if any(
                        name in proc.info["name"].lower()
                        for name in ["python", "dataloader", "preprocessing"]
                    ):
                        data_processes.append(proc)
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue

        except Exception as e:
            logger.warning(f"Failed to find data loading processes: {e}")

        return data_processes

    def _disable_atime_updates(self):
        """Disable atime updates for better performance"""
        try:
            # This requires remounting filesystems, so we'll just log it
            logger.info(
                "Consider mounting filesystems with 'noatime' for better ML performance"
            )

        except Exception as e:
            logger.warning(f"Failed to disable atime updates: {e}")

    def _setup_ml_profiling(self):
        """Setup ML profiling"""
        try:
            # Create profiling directory
            profiling_dir = "/tmp/ml_profiling"
            os.makedirs(profiling_dir, exist_ok=True)

            # Setup profiling environment variables
            os.environ["ML_PROFILING_DIR"] = profiling_dir
            os.environ["ML_PROFILING_ENABLED"] = "1"

            logger.info(f"ML profiling setup complete: {profiling_dir}")

        except Exception as e:
            logger.warning(f"ML profiling setup failed: {e}")

    def _setup_ml_metrics(self):
        """Setup ML metrics collection"""
        try:
            # Create metrics collection script
            metrics_script = """#!/bin/bash
# ML Metrics Collection Script

while true; do
    # Collect GPU metrics (if available)
    if command -v nvidia-smi &> /dev/null; then
        nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.total --format=csv,noheader,nounits >> /tmp/ml_gpu_metrics.log
    fi
    
    # Collect memory metrics
    free -m | grep Mem >> /tmp/ml_memory_metrics.log
    
    # Collect CPU metrics
    top -bn1 | grep "Cpu(s)" >> /tmp/ml_cpu_metrics.log
    
    sleep 1
done
"""

            # Write and make executable
            with open("/tmp/collect_ml_metrics.sh", "w") as f:
                f.write(metrics_script)

            os.chmod("/tmp/collect_ml_metrics.sh", 0o755)

            # Start metrics collection in background
            subprocess.Popen(
                ["/tmp/collect_ml_metrics.sh"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

            logger.info("ML metrics collection started")

        except Exception as e:
            logger.warning(f"ML metrics setup failed: {e}")

    def get_llm_optimization_status(self) -> dict:
        """Get LLM optimization status"""
        try:
            base_status = self.get_optimization_status()

            llm_status = {
                "base_optimization": base_status,
                "ml_memory": self._get_ml_memory_status(),
                "ml_networking": self._get_ml_networking_status(),
                "ml_processes": len(self._find_ml_processes()),
                "huge_pages": self._get_huge_pages_status(),
            }

            return llm_status

        except Exception as e:
            logger.error(f"Failed to get LLM optimization status: {e}")
            return {}

    def _get_ml_memory_status(self) -> dict:
        """Get ML memory optimization status"""
        try:
            return {
                "huge_pages_enabled": self._check_huge_pages_available(),
                "transparent_huge_pages": self._get_kernel_parameter(
                    "vm.transparent_hugepage_enabled"
                ),
                "memory_compaction": self._get_kernel_parameter("vm.compact_memory"),
                "page_cluster": self._get_kernel_parameter("vm.page_cluster"),
            }
        except:
            return {}

    def _get_ml_networking_status(self) -> dict:
        """Get ML networking optimization status"""
        try:
            return {
                "tcp_congestion": self._get_kernel_parameter(
                    "net.ipv4.tcp_congestion_control"
                ),
                "tcp_window_scaling": self._get_kernel_parameter(
                    "net.ipv4.tcp_window_scaling"
                ),
                "rmem_max": self._get_kernel_parameter("net.core.rmem_max"),
                "wmem_max": self._get_kernel_parameter("net.core.wmem_max"),
            }
        except:
            return {}

    def _get_huge_pages_status(self) -> dict:
        """Get huge pages status"""
        try:
            with open("/proc/meminfo", "r") as f:
                content = f.read()

            huge_pages_total = 0
            huge_pages_free = 0

            for line in content.split("\n"):
                if line.startswith("HugePages_Total:"):
                    huge_pages_total = int(line.split(":")[1].strip())
                elif line.startswith("HugePages_Free:"):
                    huge_pages_free = int(line.split(":")[1].strip())

            return {
                "total": huge_pages_total,
                "free": huge_pages_free,
                "used": huge_pages_total - huge_pages_free,
            }
        except:
            return {}

    def _get_kernel_parameter(self, param: str):
        """Get kernel parameter value"""
        try:
            with open(f"/proc/sys/{param.replace('.', '/')}", "r") as f:
                return f.read().strip()
        except:
            return "unknown"


def main():
    """Main entry point for LLM optimization"""
    import argparse

    parser = argparse.ArgumentParser(
        description="LLM Network Optimizer for Raspberry Pi"
    )
    parser.add_argument(
        "--config",
        type=str,
        default="config/llm_performance.yaml",
        help="LLM configuration file path",
    )
    parser.add_argument(
        "--status", action="store_true", help="Show current LLM optimization status"
    )
    parser.add_argument(
        "--restore", action="store_true", help="Restore original settings"
    )

    args = parser.parse_args()

    optimizer = LLMOptimizer(args.config)

    if args.restore:
        optimizer.restore_original_settings()
        print("Restored original system settings")
    elif args.status:
        status = optimizer.get_llm_optimization_status()
        print("LLM Optimization Status:")
        for key, value in status.items():
            print(f"  {key}: {value}")
    else:
        success = optimizer.optimize_for_llm()
        if success:
            print("LLM optimization completed successfully")
        else:
            print("LLM optimization failed")
            sys.exit(1)


if __name__ == "__main__":
    main()
