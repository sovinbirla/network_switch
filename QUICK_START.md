# 🚀 Quick Start Guide - Raspberry Pi Network Switch

This guide will help you quickly set up and run the Raspberry Pi Network Switch (NVLink-style) on your Raspberry Pi cluster.

## 📋 Prerequisites

### Hardware Requirements
- **3+ Raspberry Pi 4 Model B** (4GB RAM recommended)
- **High-speed Ethernet cables** (Cat6 or better)
- **Gigabit Ethernet switch** (for initial setup)
- **MicroSD cards** (32GB+ Class 10)
- **Power supplies** for each Pi

### Software Requirements
- **Raspberry Pi OS** (64-bit recommended)
- **Python 3.8+**
- **Internet connection** for initial setup

## ⚡ Quick Installation

### 1. Clone the Repository
```bash
git clone <repository-url>
cd raspberry_pi_network_switch
```

### 2. Run the Setup Script
```bash
sudo ./scripts/setup.sh
```

The setup script will:
- Install all system dependencies
- Create service user and directories
- Install Python dependencies
- Configure systemd services
- Apply network optimizations
- Set up monitoring and backup

### 3. Configure Network Settings
Edit the network configuration:
```bash
sudo nano /opt/raspberry_pi_network_switch/config/network.yaml
```

Update the IP addresses to match your network:
```yaml
network:
  master_node: "192.168.1.100"  # Your master Pi IP
  nodes:
    - id: 1
      ip: "192.168.1.101"       # Pi 1 IP
      role: "switch"
    - id: 2
      ip: "192.168.1.102"       # Pi 2 IP
      role: "switch"
    - id: 3
      ip: "192.168.1.103"       # Pi 3 IP
      role: "switch"
```

### 4. Start the Services
```bash
# Start all services
sudo systemctl start raspberry-pi-switch*

# Enable services to start on boot
sudo systemctl enable raspberry-pi-switch*

# Check service status
sudo systemctl status raspberry-pi-switch*
```

### 5. Access the Dashboard
Open your web browser and navigate to:
```
http://<your-pi-ip>:8080
```

## 🔧 Configuration

### Network Optimization
Apply performance optimizations:
```bash
sudo /opt/raspberry_pi_network_switch/venv/bin/python \
  /opt/raspberry_pi_network_switch/src/network/optimizer.py \
  --config /opt/raspberry_pi_network_switch/config/performance.yaml
```

### Performance Profiles
Choose a performance profile:
- **High Performance**: Maximum throughput, higher power usage
- **Balanced**: Good performance with moderate power usage
- **Power Saving**: Lower performance, minimal power usage

## 📊 Monitoring

### Dashboard Features
- **Real-time metrics**: CPU, memory, network usage
- **Performance trends**: Latency and throughput graphs
- **Node status**: Health and connectivity of all nodes
- **Network health**: Overall system health score

### Command Line Monitoring
```bash
# View service logs
sudo journalctl -u raspberry-pi-switch.service -f

# Check system resources
htop

# Monitor network traffic
iftop

# Check network interfaces
ip addr show
```

## 🛠️ Troubleshooting

### Common Issues

#### 1. Service Not Starting
```bash
# Check service status
sudo systemctl status raspberry-pi-switch.service

# View detailed logs
sudo journalctl -u raspberry-pi-switch.service -n 50

# Restart service
sudo systemctl restart raspberry-pi-switch.service
```

#### 2. Network Connectivity Issues
```bash
# Test network connectivity
ping 192.168.1.101
ping 192.168.1.102
ping 192.168.1.103

# Check network configuration
ip route show
ip addr show
```

#### 3. Performance Issues
```bash
# Check CPU and memory usage
top

# Monitor network performance
iperf3 -s  # On one Pi
iperf3 -c <other-pi-ip>  # On another Pi

# Check kernel parameters
sysctl net.core.rmem_max
sysctl net.core.wmem_max
```

#### 4. Dashboard Not Accessible
```bash
# Check if dashboard service is running
sudo systemctl status raspberry-pi-switch-dashboard.service

# Check if port 8080 is listening
sudo netstat -tlnp | grep 8080

# Restart dashboard service
sudo systemctl restart raspberry-pi-switch-dashboard.service
```

## 🔄 Maintenance

### Backup Configuration
```bash
# Manual backup
sudo /opt/raspberry_pi_network_switch/scripts/backup.sh

# Automatic backups run daily at 2 AM
```

### Update System
```bash
# Update system packages
sudo apt update && sudo apt upgrade

# Update Python dependencies
sudo /opt/raspberry_pi_network_switch/venv/bin/pip install -r requirements.txt
```

### Performance Tuning
```bash
# Apply performance optimizations
sudo /opt/raspberry_pi_network_switch/venv/bin/python \
  /opt/raspberry_pi_network_switch/src/network/optimizer.py

# Check optimization status
sudo /opt/raspberry_pi_network_switch/venv/bin/python \
  /opt/raspberry_pi_network_switch/src/network/optimizer.py --status
```

## 📈 Performance Benchmarks

### Expected Performance
| Metric | Target | Typical |
|--------|--------|---------|
| Latency | < 1ms | 0.8ms |
| Throughput | > 1Gbps | 1.2Gbps |
| Packet Loss | < 0.01% | 0.005% |
| CPU Usage | < 50% | 30-40% |
| Memory Usage | < 80% | 60-70% |

### Testing Performance
```bash
# Test latency
ping -c 100 192.168.1.101

# Test throughput
iperf3 -c 192.168.1.101 -t 30

# Test packet loss
mtr 192.168.1.101
```

## 🔒 Security

### Basic Security
- Change default passwords
- Use SSH keys instead of passwords
- Keep system updated
- Monitor logs for suspicious activity

### Network Security
- Use VLANs to isolate traffic
- Implement firewall rules
- Monitor network traffic
- Use encrypted connections

## 📞 Support

### Getting Help
1. Check the logs: `sudo journalctl -u raspberry-pi-switch.service`
2. Review configuration files in `/opt/raspberry_pi_network_switch/config/`
3. Check system resources: `htop`, `free`, `df`
4. Test network connectivity: `ping`, `traceroute`

### Useful Commands
```bash
# Service management
sudo systemctl start/stop/restart raspberry-pi-switch*
sudo systemctl status raspberry-pi-switch*

# Log viewing
sudo journalctl -u raspberry-pi-switch.service -f
sudo tail -f /var/log/raspberry_pi_switch/*.log

# Configuration
sudo nano /opt/raspberry_pi_network_switch/config/network.yaml
sudo nano /opt/raspberry_pi_network_switch/config/performance.yaml

# Performance testing
iperf3 -s  # Server mode
iperf3 -c <ip>  # Client mode
```

## 🎯 Next Steps

1. **Scale Up**: Add more Raspberry Pi nodes
2. **Monitor**: Set up Grafana dashboards
3. **Automate**: Create custom scripts for your use case
4. **Optimize**: Fine-tune performance for your specific needs
5. **Secure**: Implement additional security measures

---

**Happy Networking! 🚀**

For more detailed information, see the main [README.md](README.md) file. 