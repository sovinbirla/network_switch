#!/bin/bash

# Raspberry Pi Network Switch Setup Script
# This script installs and configures the network switch on a Raspberry Pi

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
PROJECT_DIR="/opt/raspberry_pi_network_switch"
SERVICE_USER="switch"
SERVICE_GROUP="switch"
LOG_DIR="/var/log/raspberry_pi_switch"
BACKUP_DIR="/var/backups/raspberry_pi_switch"

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to check if running as root
check_root() {
    if [[ $EUID -ne 0 ]]; then
        print_error "This script must be run as root"
        exit 1
    fi
}

# Function to check system requirements
check_requirements() {
    print_status "Checking system requirements..."
    
    # Check if running on Raspberry Pi
    if ! grep -q "Raspberry Pi" /proc/cpuinfo 2>/dev/null; then
        print_warning "This script is designed for Raspberry Pi. Continue anyway? (y/N)"
        read -r response
        if [[ ! "$response" =~ ^[Yy]$ ]]; then
            exit 1
        fi
    fi
    
    # Check Python version
    if ! command -v python3 &> /dev/null; then
        print_error "Python 3 is required but not installed"
        exit 1
    fi
    
    python_version=$(python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
    if [[ $(echo "$python_version < 3.8" | bc -l) -eq 1 ]]; then
        print_error "Python 3.8 or higher is required. Current version: $python_version"
        exit 1
    fi
    
    print_success "System requirements check passed"
}

# Function to install system dependencies
install_dependencies() {
    print_status "Installing system dependencies..."
    
    # Update package list
    apt-get update
    
    # Install required packages
    apt-get install -y \
        python3-pip \
        python3-venv \
        python3-dev \
        build-essential \
        git \
        curl \
        wget \
        htop \
        iotop \
        iftop \
        nethogs \
        ethtool \
        sysstat \
        lm-sensors \
        python3-psutil \
        python3-yaml \
        python3-aiohttp \
        python3-asyncio \
        python3-requests \
        python3-argparse \
        python3-dataclasses \
        python3-enum \
        python3-typing \
        python3-json \
        python3-time \
        python3-logging \
        python3-threading \
        python3-struct \
        python3-socket \
        python3-subprocess \
        python3-os \
        python3-sys \
        python3-datetime \
        python3-math \
        python3-statistics
    
    print_success "System dependencies installed"
}

# Function to create service user
create_service_user() {
    print_status "Creating service user..."
    
    if ! id "$SERVICE_USER" &>/dev/null; then
        useradd -r -s /bin/false -d "$PROJECT_DIR" "$SERVICE_USER"
        print_success "Created service user: $SERVICE_USER"
    else
        print_status "Service user already exists: $SERVICE_USER"
    fi
    
    # Create service group if it doesn't exist
    if ! getent group "$SERVICE_GROUP" &>/dev/null; then
        groupadd "$SERVICE_GROUP"
        print_success "Created service group: $SERVICE_GROUP"
    fi
    
    # Add user to group
    usermod -a -G "$SERVICE_GROUP" "$SERVICE_USER"
}

# Function to create directories
create_directories() {
    print_status "Creating directories..."
    
    # Create project directory
    mkdir -p "$PROJECT_DIR"
    
    # Create log directory
    mkdir -p "$LOG_DIR"
    
    # Create backup directory
    mkdir -p "$BACKUP_DIR"
    
    # Create configuration directory
    mkdir -p "$PROJECT_DIR/config"
    
    # Set permissions
    chown -R "$SERVICE_USER:$SERVICE_GROUP" "$PROJECT_DIR"
    chown -R "$SERVICE_USER:$SERVICE_GROUP" "$LOG_DIR"
    chown -R "$SERVICE_USER:$SERVICE_GROUP" "$BACKUP_DIR"
    
    # Set directory permissions
    chmod 755 "$PROJECT_DIR"
    chmod 755 "$LOG_DIR"
    chmod 755 "$BACKUP_DIR"
    
    print_success "Directories created and permissions set"
}

# Function to install Python dependencies
install_python_dependencies() {
    print_status "Installing Python dependencies..."
    
    # Create virtual environment
    python3 -m venv "$PROJECT_DIR/venv"
    
    # Activate virtual environment
    source "$PROJECT_DIR/venv/bin/activate"
    
    # Upgrade pip
    pip install --upgrade pip
    
    # Install Python packages
    pip install \
        aiohttp==3.8.5 \
        psutil==5.9.5 \
        pyyaml==6.0 \
        asyncio-mqtt==0.11.1 \
        prometheus-client==0.16.0 \
        grafana-api==1.0.3 \
        elasticsearch==8.8.0 \
        redis==4.6.0 \
        docker==6.1.3 \
        kubernetes==26.1.0 \
        jinja2==3.1.2 \
        click==8.1.7 \
        rich==13.4.2 \
        tabulate==0.9.0 \
        colorama==0.4.6
    
    print_success "Python dependencies installed"
}

# Function to copy project files
copy_project_files() {
    print_status "Copying project files..."
    
    # Get the directory where this script is located
    SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
    PROJECT_SOURCE_DIR="$(dirname "$SCRIPT_DIR")"
    
    # Copy project files
    cp -r "$PROJECT_SOURCE_DIR"/* "$PROJECT_DIR/"
    
    # Set proper permissions
    chown -R "$SERVICE_USER:$SERVICE_GROUP" "$PROJECT_DIR"
    chmod +x "$PROJECT_DIR"/scripts/*.sh
    chmod +x "$PROJECT_DIR"/src/**/*.py
    
    print_success "Project files copied"
}

# Function to create systemd service
create_systemd_service() {
    print_status "Creating systemd service..."
    
    cat > /etc/systemd/system/raspberry-pi-switch.service << EOF
[Unit]
Description=Raspberry Pi Network Switch
After=network.target
Wants=network.target

[Service]
Type=simple
User=$SERVICE_USER
Group=$SERVICE_GROUP
WorkingDirectory=$PROJECT_DIR
Environment=PATH=$PROJECT_DIR/venv/bin
ExecStart=$PROJECT_DIR/venv/bin/python $PROJECT_DIR/src/core/switch_engine.py --node-id 1 --config $PROJECT_DIR/config/network.yaml
ExecReload=/bin/kill -HUP \$MAINPID
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal
SyslogIdentifier=raspberry-pi-switch

# Performance optimizations
Nice=-10
IOSchedulingClass=1
IOSchedulingPriority=4
CPUSchedulingPolicy=1
CPUSchedulingPriority=50

[Install]
WantedBy=multi-user.target
EOF
    
    # Reload systemd
    systemctl daemon-reload
    
    # Enable service
    systemctl enable raspberry-pi-switch.service
    
    print_success "Systemd service created and enabled"
}

# Function to create dashboard service
create_dashboard_service() {
    print_status "Creating dashboard service..."
    
    cat > /etc/systemd/system/raspberry-pi-switch-dashboard.service << EOF
[Unit]
Description=Raspberry Pi Network Switch Dashboard
After=raspberry-pi-switch.service
Wants=raspberry-pi-switch.service

[Service]
Type=simple
User=$SERVICE_USER
Group=$SERVICE_GROUP
WorkingDirectory=$PROJECT_DIR
Environment=PATH=$PROJECT_DIR/venv/bin
ExecStart=$PROJECT_DIR/venv/bin/python $PROJECT_DIR/src/monitoring/dashboard.py --config $PROJECT_DIR/config/network.yaml
ExecReload=/bin/kill -HUP \$MAINPID
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal
SyslogIdentifier=raspberry-pi-switch-dashboard

[Install]
WantedBy=multi-user.target
EOF
    
    # Reload systemd
    systemctl daemon-reload
    
    # Enable service
    systemctl enable raspberry-pi-switch-dashboard.service
    
    print_success "Dashboard service created and enabled"
}

# Function to configure network optimization
configure_network_optimization() {
    print_status "Configuring network optimization..."
    
    # Run network optimizer
    "$PROJECT_DIR/venv/bin/python" "$PROJECT_DIR/src/network/optimizer.py" --config "$PROJECT_DIR/config/performance.yaml"
    
    print_success "Network optimization configured"
}

# Function to create log rotation
setup_log_rotation() {
    print_status "Setting up log rotation..."
    
    cat > /etc/logrotate.d/raspberry-pi-switch << EOF
$LOG_DIR/*.log {
    daily
    missingok
    rotate 7
    compress
    delaycompress
    notifempty
    create 644 $SERVICE_USER $SERVICE_GROUP
    postrotate
        systemctl reload raspberry-pi-switch.service
    endscript
}
EOF
    
    print_success "Log rotation configured"
}

# Function to create backup script
create_backup_script() {
    print_status "Creating backup script..."
    
    cat > "$PROJECT_DIR/scripts/backup.sh" << 'EOF'
#!/bin/bash

# Backup script for Raspberry Pi Network Switch

BACKUP_DIR="/var/backups/raspberry_pi_switch"
PROJECT_DIR="/opt/raspberry_pi_network_switch"
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_NAME="raspberry_pi_switch_backup_$DATE.tar.gz"

# Create backup
tar -czf "$BACKUP_DIR/$BACKUP_NAME" \
    -C /opt raspberry_pi_network_switch \
    -C /etc systemd/system/raspberry-pi-switch*.service \
    -C /etc logrotate.d/raspberry-pi-switch

# Remove old backups (keep last 7 days)
find "$BACKUP_DIR" -name "raspberry_pi_switch_backup_*.tar.gz" -mtime +7 -delete

echo "Backup created: $BACKUP_DIR/$BACKUP_NAME"
EOF
    
    chmod +x "$PROJECT_DIR/scripts/backup.sh"
    
    # Add to crontab
    (crontab -l 2>/dev/null; echo "0 2 * * * $PROJECT_DIR/scripts/backup.sh") | crontab -
    
    print_success "Backup script created and scheduled"
}

# Function to create monitoring script
create_monitoring_script() {
    print_status "Creating monitoring script..."
    
    cat > "$PROJECT_DIR/scripts/monitor.sh" << 'EOF'
#!/bin/bash

# Monitoring script for Raspberry Pi Network Switch

PROJECT_DIR="/opt/raspberry_pi_network_switch"
LOG_FILE="/var/log/raspberry_pi_switch/monitor.log"

# Check if services are running
check_service() {
    local service_name=$1
    if systemctl is-active --quiet "$service_name"; then
        echo "$(date): $service_name is running" >> "$LOG_FILE"
    else
        echo "$(date): $service_name is not running - restarting" >> "$LOG_FILE"
        systemctl restart "$service_name"
    fi
}

# Check system resources
check_resources() {
    local cpu_usage=$(top -bn1 | grep "Cpu(s)" | awk '{print $2}' | cut -d'%' -f1)
    local memory_usage=$(free | grep Mem | awk '{printf("%.2f", $3/$2 * 100.0)}')
    
    if (( $(echo "$cpu_usage > 90" | bc -l) )); then
        echo "$(date): High CPU usage: ${cpu_usage}%" >> "$LOG_FILE"
    fi
    
    if (( $(echo "$memory_usage > 90" | bc -l) )); then
        echo "$(date): High memory usage: ${memory_usage}%" >> "$LOG_FILE"
    fi
}

# Check network connectivity
check_network() {
    local nodes=("192.168.1.101" "192.168.1.102" "192.168.1.103")
    
    for node in "${nodes[@]}"; do
        if ! ping -c 1 -W 5 "$node" &>/dev/null; then
            echo "$(date): Node $node is not responding" >> "$LOG_FILE"
        fi
    done
}

# Main monitoring loop
while true; do
    check_service "raspberry-pi-switch.service"
    check_service "raspberry-pi-switch-dashboard.service"
    check_resources
    check_network
    sleep 60
done
EOF
    
    chmod +x "$PROJECT_DIR/scripts/monitor.sh"
    
    # Create systemd service for monitoring
    cat > /etc/systemd/system/raspberry-pi-switch-monitor.service << EOF
[Unit]
Description=Raspberry Pi Network Switch Monitor
After=raspberry-pi-switch.service
Wants=raspberry-pi-switch.service

[Service]
Type=simple
User=$SERVICE_USER
Group=$SERVICE_GROUP
WorkingDirectory=$PROJECT_DIR
ExecStart=$PROJECT_DIR/scripts/monitor.sh
Restart=always
RestartSec=60

[Install]
WantedBy=multi-user.target
EOF
    
    systemctl daemon-reload
    systemctl enable raspberry-pi-switch-monitor.service
    
    print_success "Monitoring script created and enabled"
}

# Function to display installation summary
display_summary() {
    print_success "Installation completed successfully!"
    echo
    echo "Installation Summary:"
    echo "===================="
    echo "Project Directory: $PROJECT_DIR"
    echo "Service User: $SERVICE_USER"
    echo "Log Directory: $LOG_DIR"
    echo "Backup Directory: $BACKUP_DIR"
    echo
    echo "Services Created:"
    echo "- raspberry-pi-switch.service"
    echo "- raspberry-pi-switch-dashboard.service"
    echo "- raspberry-pi-switch-monitor.service"
    echo
    echo "Next Steps:"
    echo "1. Configure network settings in $PROJECT_DIR/config/network.yaml"
    echo "2. Start services: systemctl start raspberry-pi-switch.service"
    echo "3. Access dashboard: http://$(hostname -I | awk '{print $1}'):8080"
    echo "4. Check logs: journalctl -u raspberry-pi-switch.service -f"
    echo
    echo "Useful Commands:"
    echo "- Start all services: systemctl start raspberry-pi-switch*"
    echo "- Stop all services: systemctl stop raspberry-pi-switch*"
    echo "- Check status: systemctl status raspberry-pi-switch*"
    echo "- View logs: journalctl -u raspberry-pi-switch.service"
    echo "- Optimize network: $PROJECT_DIR/venv/bin/python $PROJECT_DIR/src/network/optimizer.py"
    echo
}

# Main installation function
main() {
    print_status "Starting Raspberry Pi Network Switch installation..."
    
    check_root
    check_requirements
    install_dependencies
    create_service_user
    create_directories
    install_python_dependencies
    copy_project_files
    create_systemd_service
    create_dashboard_service
    configure_network_optimization
    setup_log_rotation
    create_backup_script
    create_monitoring_script
    display_summary
    
    print_success "Installation completed!"
}

# Run main function
main "$@" 