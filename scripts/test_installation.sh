#!/bin/bash

# Raspberry Pi Network Switch Installation Test Script
# This script verifies that all components are properly installed and configured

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
LOG_DIR="/var/log/raspberry_pi_switch"

# Test results
TESTS_PASSED=0
TESTS_FAILED=0

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[PASS]${NC} $1"
    ((TESTS_PASSED++))
}

print_error() {
    echo -e "${RED}[FAIL]${NC} $1"
    ((TESTS_FAILED++))
}

print_warning() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

# Function to check if running as root
check_root() {
    if [[ $EUID -ne 0 ]]; then
        print_error "This script must be run as root"
        exit 1
    fi
}

# Function to test directory structure
test_directories() {
    print_status "Testing directory structure..."
    
    local dirs=("$PROJECT_DIR" "$LOG_DIR" "/var/backups/raspberry_pi_switch")
    
    for dir in "${dirs[@]}"; do
        if [[ -d "$dir" ]]; then
            print_success "Directory exists: $dir"
        else
            print_error "Directory missing: $dir"
        fi
    done
}

# Function to test service user
test_service_user() {
    print_status "Testing service user..."
    
    if id "$SERVICE_USER" &>/dev/null; then
        print_success "Service user exists: $SERVICE_USER"
    else
        print_error "Service user missing: $SERVICE_USER"
    fi
    
    if getent group "$SERVICE_USER" &>/dev/null; then
        print_success "Service group exists: $SERVICE_USER"
    else
        print_error "Service group missing: $SERVICE_USER"
    fi
}

# Function to test Python environment
test_python_environment() {
    print_status "Testing Python environment..."
    
    if [[ -d "$PROJECT_DIR/venv" ]]; then
        print_success "Virtual environment exists"
        
        # Test Python version
        local python_version=$("$PROJECT_DIR/venv/bin/python" --version 2>&1)
        if [[ $python_version == *"Python 3"* ]]; then
            print_success "Python 3 is available: $python_version"
        else
            print_error "Python 3 not available in virtual environment"
        fi
        
        # Test key packages
        local packages=("aiohttp" "psutil" "pyyaml" "asyncio")
        for package in "${packages[@]}"; do
            if "$PROJECT_DIR/venv/bin/python" -c "import $package" 2>/dev/null; then
                print_success "Package available: $package"
            else
                print_error "Package missing: $package"
            fi
        done
    else
        print_error "Virtual environment missing"
    fi
}

# Function to test systemd services
test_systemd_services() {
    print_status "Testing systemd services..."
    
    local services=("raspberry-pi-switch" "raspberry-pi-switch-dashboard" "raspberry-pi-switch-monitor")
    
    for service in "${services[@]}"; do
        if systemctl list-unit-files | grep -q "$service.service"; then
            print_success "Service exists: $service.service"
            
            if systemctl is-enabled "$service.service" &>/dev/null; then
                print_success "Service enabled: $service.service"
            else
                print_warning "Service not enabled: $service.service"
            fi
        else
            print_error "Service missing: $service.service"
        fi
    done
}

# Function to test configuration files
test_configuration_files() {
    print_status "Testing configuration files..."
    
    local config_files=(
        "$PROJECT_DIR/config/network.yaml"
        "$PROJECT_DIR/config/performance.yaml"
    )
    
    for file in "${config_files[@]}"; do
        if [[ -f "$file" ]]; then
            print_success "Configuration file exists: $file"
            
            # Test YAML syntax
            if "$PROJECT_DIR/venv/bin/python" -c "import yaml; yaml.safe_load(open('$file'))" 2>/dev/null; then
                print_success "YAML syntax valid: $file"
            else
                print_error "YAML syntax invalid: $file"
            fi
        else
            print_error "Configuration file missing: $file"
        fi
    done
}

# Function to test Python modules
test_python_modules() {
    print_status "Testing Python modules..."
    
    local modules=(
        "src/core/switch_engine.py"
        "src/network/optimizer.py"
        "src/monitoring/dashboard.py"
    )
    
    for module in "${modules[@]}"; do
        if [[ -f "$PROJECT_DIR/$module" ]]; then
            print_success "Python module exists: $module"
            
            # Test syntax
            if "$PROJECT_DIR/venv/bin/python" -m py_compile "$PROJECT_DIR/$module" 2>/dev/null; then
                print_success "Python syntax valid: $module"
            else
                print_error "Python syntax invalid: $module"
            fi
        else
            print_error "Python module missing: $module"
        fi
    done
}

# Function to test network connectivity
test_network_connectivity() {
    print_status "Testing network connectivity..."
    
    # Test local network interface
    if ip addr show | grep -q "inet "; then
        print_success "Network interfaces configured"
    else
        print_error "No network interfaces found"
    fi
    
    # Test DNS resolution
    if nslookup google.com &>/dev/null; then
        print_success "DNS resolution working"
    else
        print_warning "DNS resolution may have issues"
    fi
    
    # Test internet connectivity
    if ping -c 1 8.8.8.8 &>/dev/null; then
        print_success "Internet connectivity available"
    else
        print_warning "Internet connectivity not available"
    fi
}

# Function to test system resources
test_system_resources() {
    print_status "Testing system resources..."
    
    # Check available memory
    local available_memory=$(free -m | awk 'NR==2{printf "%.0f", $7*100/$2}')
    if [[ $available_memory -gt 20 ]]; then
        print_success "Sufficient memory available: ${available_memory}% free"
    else
        print_warning "Low memory available: ${available_memory}% free"
    fi
    
    # Check available disk space
    local available_disk=$(df / | awk 'NR==2{printf "%.0f", $4*100/$2}')
    if [[ $available_disk -gt 10 ]]; then
        print_success "Sufficient disk space available: ${available_disk}% free"
    else
        print_warning "Low disk space available: ${available_disk}% free"
    fi
    
    # Check CPU load
    local cpu_load=$(uptime | awk -F'load average:' '{print $2}' | awk '{print $1}' | sed 's/,//')
    if (( $(echo "$cpu_load < 2.0" | bc -l) )); then
        print_success "CPU load acceptable: $cpu_load"
    else
        print_warning "High CPU load: $cpu_load"
    fi
}

# Function to test kernel parameters
test_kernel_parameters() {
    print_status "Testing kernel parameters..."
    
    local params=(
        "net.core.rmem_max"
        "net.core.wmem_max"
        "net.ipv4.tcp_congestion_control"
        "vm.swappiness"
    )
    
    for param in "${params[@]}"; do
        local value=$(sysctl -n "$param" 2>/dev/null || echo "not_set")
        if [[ "$value" != "not_set" ]]; then
            print_success "Kernel parameter set: $param = $value"
        else
            print_warning "Kernel parameter not set: $param"
        fi
    done
}

# Function to test services functionality
test_services_functionality() {
    print_status "Testing services functionality..."
    
    # Test if switch engine can start
    if timeout 10s "$PROJECT_DIR/venv/bin/python" "$PROJECT_DIR/src/core/switch_engine.py" --help &>/dev/null; then
        print_success "Switch engine can start"
    else
        print_error "Switch engine cannot start"
    fi
    
    # Test if optimizer can run
    if timeout 10s "$PROJECT_DIR/venv/bin/python" "$PROJECT_DIR/src/network/optimizer.py" --help &>/dev/null; then
        print_success "Network optimizer can run"
    else
        print_error "Network optimizer cannot run"
    fi
    
    # Test if dashboard can start
    if timeout 10s "$PROJECT_DIR/venv/bin/python" "$PROJECT_DIR/src/monitoring/dashboard.py" --help &>/dev/null; then
        print_success "Dashboard can start"
    else
        print_error "Dashboard cannot start"
    fi
}

# Function to test log files
test_log_files() {
    print_status "Testing log files..."
    
    if [[ -d "$LOG_DIR" ]]; then
        print_success "Log directory exists"
        
        # Check if log files are writable
        local test_log="$LOG_DIR/test.log"
        if echo "test" > "$test_log" 2>/dev/null; then
            print_success "Log directory is writable"
            rm -f "$test_log"
        else
            print_error "Log directory is not writable"
        fi
    else
        print_error "Log directory missing"
    fi
}

# Function to test backup functionality
test_backup_functionality() {
    print_status "Testing backup functionality..."
    
    if [[ -f "$PROJECT_DIR/scripts/backup.sh" ]]; then
        print_success "Backup script exists"
        
        if [[ -x "$PROJECT_DIR/scripts/backup.sh" ]]; then
            print_success "Backup script is executable"
        else
            print_error "Backup script is not executable"
        fi
    else
        print_error "Backup script missing"
    fi
}

# Function to display test summary
display_summary() {
    echo
    echo "Test Summary"
    echo "============"
    echo "Tests Passed: $TESTS_PASSED"
    echo "Tests Failed: $TESTS_FAILED"
    echo "Total Tests: $((TESTS_PASSED + TESTS_FAILED))"
    
    if [[ $TESTS_FAILED -eq 0 ]]; then
        echo
        print_success "All tests passed! Installation is working correctly."
        echo
        echo "Next Steps:"
        echo "1. Configure network settings in $PROJECT_DIR/config/network.yaml"
        echo "2. Start services: systemctl start raspberry-pi-switch*"
        echo "3. Access dashboard: http://$(hostname -I | awk '{print $1}'):8080"
    else
        echo
        print_error "Some tests failed. Please review the errors above."
        echo
        echo "Troubleshooting:"
        echo "1. Check the setup script output for errors"
        echo "2. Verify all dependencies are installed"
        echo "3. Check file permissions and ownership"
        echo "4. Review system logs for additional information"
    fi
}

# Main test function
main() {
    print_status "Starting Raspberry Pi Network Switch installation test..."
    
    check_root
    
    test_directories
    test_service_user
    test_python_environment
    test_systemd_services
    test_configuration_files
    test_python_modules
    test_network_connectivity
    test_system_resources
    test_kernel_parameters
    test_services_functionality
    test_log_files
    test_backup_functionality
    
    display_summary
}

# Run main function
main "$@" 