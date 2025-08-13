#!/usr/bin/env python3
"""
Threading Tutorial - Using Raspberry Pi Network Switch Examples
Learn threading concepts with real-world examples from our network switch project
"""

import threading
import time
import queue
import logging
from typing import Dict, List
from dataclasses import dataclass
from enum import Enum

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(threadName)s - %(message)s"
)
logger = logging.getLogger(__name__)


# ============================================================================
# 1. BASIC THREADING CONCEPTS
# ============================================================================


def basic_threading_example():
    """Basic threading example - running tasks concurrently"""

    def worker_function(worker_id: int, duration: int):
        """A simple worker function that simulates work"""
        logger.info(f"Worker {worker_id} starting work for {duration} seconds")
        time.sleep(duration)  # Simulate work
        logger.info(f"Worker {worker_id} finished work")

    # Create threads
    thread1 = threading.Thread(target=worker_function, args=(1, 3), name="Worker-1")
    thread2 = threading.Thread(target=worker_function, args=(2, 2), name="Worker-2")
    thread3 = threading.Thread(target=worker_function, args=(3, 4), name="Worker-3")

    # Start threads
    logger.info("Starting all worker threads...")
    thread1.start()
    thread2.start()
    thread3.start()

    # Wait for all threads to complete
    thread1.join()
    thread2.join()
    thread3.join()

    logger.info("All worker threads completed!")


# ============================================================================
# 2. THREADING WITH SHARED DATA (FROM OUR SWITCH ENGINE)
# ============================================================================


class ThreadSafeMetrics:
    """Thread-safe metrics collection (similar to our switch engine)"""

    def __init__(self):
        self._lock = threading.Lock()  # Thread safety lock
        self._metrics = {
            "packets_processed": 0,
            "total_throughput": 0,
            "average_latency": 0,
            "packet_loss": 0,
        }

    def update_metrics(self, processing_time: float, packet_size: int):
        """Thread-safe method to update metrics"""
        with self._lock:  # Acquire lock before accessing shared data
            self._metrics["packets_processed"] += 1

            # Update average latency
            current_avg = self._metrics["average_latency"]
            packet_count = self._metrics["packets_processed"]
            self._metrics["average_latency"] = (
                current_avg * (packet_count - 1) + processing_time
            ) / packet_count

            # Update throughput
            self._metrics["total_throughput"] += packet_size

    def get_metrics(self) -> Dict:
        """Thread-safe method to get metrics"""
        with self._lock:
            return self._metrics.copy()  # Return a copy to avoid race conditions


def shared_data_example():
    """Example of thread-safe shared data access"""

    metrics = ThreadSafeMetrics()

    def packet_processor(processor_id: int, num_packets: int):
        """Simulate packet processing with metrics updates"""
        for i in range(num_packets):
            # Simulate packet processing
            processing_time = time.time() % 0.1  # Random processing time
            packet_size = 1024 + (i * 100)  # Varying packet sizes

            # Update metrics (thread-safe)
            metrics.update_metrics(processing_time, packet_size)

            time.sleep(0.01)  # Small delay to simulate work

        logger.info(f"Processor {processor_id} completed {num_packets} packets")

    # Create multiple packet processors
    processors = []
    for i in range(3):
        processor = threading.Thread(
            target=packet_processor, args=(i, 10), name=f"PacketProcessor-{i}"
        )
        processors.append(processor)

    # Start all processors
    logger.info("Starting packet processors...")
    for processor in processors:
        processor.start()

    # Monitor metrics while processors are running
    for _ in range(5):
        current_metrics = metrics.get_metrics()
        logger.info(f"Current metrics: {current_metrics}")
        time.sleep(0.5)

    # Wait for completion
    for processor in processors:
        processor.join()

    final_metrics = metrics.get_metrics()
    logger.info(f"Final metrics: {final_metrics}")


# ============================================================================
# 3. THREADING WITH QUEUES (PRODUCER-CONSUMER PATTERN)
# ============================================================================


class PacketQueue:
    """Thread-safe packet queue (similar to our switch engine's packet queue)"""

    def __init__(self, maxsize: int = 1000):
        self.queue = queue.Queue(maxsize=maxsize)
        self.running = True

    def put_packet(self, packet_data: str):
        """Producer: Add packet to queue"""
        try:
            self.queue.put(packet_data, timeout=1)
            logger.info(f"Added packet to queue: {packet_data[:20]}...")
        except queue.Full:
            logger.warning("Queue is full, dropping packet")

    def get_packet(self) -> str:
        """Consumer: Get packet from queue"""
        try:
            packet = self.queue.get(timeout=1)
            logger.info(f"Processing packet: {packet[:20]}...")
            return packet
        except queue.Empty:
            return None

    def stop(self):
        """Stop the queue"""
        self.running = False


def producer_consumer_example():
    """Producer-consumer pattern with threading"""

    packet_queue = PacketQueue(maxsize=50)

    def packet_producer(producer_id: int, num_packets: int):
        """Producer thread - generates packets"""
        for i in range(num_packets):
            if not packet_queue.running:
                break

            # Create a packet
            packet_data = f"Packet-{producer_id}-{i}-{time.time()}"
            packet_queue.put_packet(packet_data)
            time.sleep(0.1)  # Simulate packet generation time

        logger.info(f"Producer {producer_id} finished")

    def packet_consumer(consumer_id: int):
        """Consumer thread - processes packets"""
        processed_count = 0

        while packet_queue.running:
            packet = packet_queue.get_packet()
            if packet is None:
                continue

            # Simulate packet processing
            time.sleep(0.05)  # Processing time
            processed_count += 1

            if processed_count % 5 == 0:
                logger.info(
                    f"Consumer {consumer_id} processed {processed_count} packets"
                )

    # Create producers and consumers
    producers = []
    consumers = []

    # Start 2 producers
    for i in range(2):
        producer = threading.Thread(
            target=packet_producer, args=(i, 20), name=f"Producer-{i}"
        )
        producers.append(producer)

    # Start 3 consumers
    for i in range(3):
        consumer = threading.Thread(
            target=packet_consumer, args=(i,), name=f"Consumer-{i}"
        )
        consumers.append(consumer)

    # Start all threads
    logger.info("Starting producer-consumer threads...")
    for producer in producers:
        producer.start()
    for consumer in consumers:
        consumer.start()

    # Wait for producers to finish
    for producer in producers:
        producer.join()

    # Stop consumers after producers finish
    packet_queue.stop()
    for consumer in consumers:
        consumer.join()

    logger.info("Producer-consumer example completed!")


# ============================================================================
# 4. THREADING WITH EVENTS (COORDINATION)
# ============================================================================


class NetworkSwitch:
    """Simplified network switch with event coordination"""

    def __init__(self):
        self.running = True
        self.stop_event = threading.Event()
        self.heartbeat_event = threading.Event()
        self.packet_queue = queue.Queue(maxsize=100)
        self.metrics = ThreadSafeMetrics()

    def packet_processor(self):
        """Main packet processing thread"""
        logger.info("Packet processor started")

        while not self.stop_event.is_set():
            try:
                # Process packets with timeout
                packet = self.packet_queue.get(timeout=1)
                start_time = time.time()

                # Simulate packet processing
                time.sleep(0.01)

                processing_time = time.time() - start_time
                self.metrics.update_metrics(processing_time, len(packet))

            except queue.Empty:
                continue

        logger.info("Packet processor stopped")

    def heartbeat_sender(self):
        """Heartbeat thread - sends periodic heartbeats"""
        logger.info("Heartbeat sender started")

        while not self.stop_event.is_set():
            # Send heartbeat
            logger.info("Sending heartbeat...")
            self.heartbeat_event.set()

            # Wait for next heartbeat
            time.sleep(2)

        logger.info("Heartbeat sender stopped")

    def metrics_reporter(self):
        """Metrics reporting thread"""
        logger.info("Metrics reporter started")

        while not self.stop_event.is_set():
            metrics = self.metrics.get_metrics()
            logger.info(f"Current metrics: {metrics}")
            time.sleep(5)

        logger.info("Metrics reporter stopped")

    def start(self):
        """Start all switch threads"""
        # Create threads
        self.processor_thread = threading.Thread(
            target=self.packet_processor, name="PacketProcessor"
        )
        self.heartbeat_thread = threading.Thread(
            target=self.heartbeat_sender, name="HeartbeatSender"
        )
        self.metrics_thread = threading.Thread(
            target=self.metrics_reporter, name="MetricsReporter"
        )

        # Start threads
        self.processor_thread.start()
        self.heartbeat_thread.start()
        self.metrics_thread.start()

        logger.info("Network switch started")

    def stop(self):
        """Stop all switch threads"""
        logger.info("Stopping network switch...")
        self.stop_event.set()

        # Wait for threads to finish
        self.processor_thread.join()
        self.heartbeat_thread.join()
        self.metrics_thread.join()

        logger.info("Network switch stopped")


def event_coordination_example():
    """Example of thread coordination using events"""

    switch = NetworkSwitch()

    # Start the switch
    switch.start()

    # Simulate packet generation
    def packet_generator():
        for i in range(50):
            if not switch.running:
                break
            packet = f"Data-Packet-{i}-{time.time()}"
            switch.packet_queue.put(packet)
            time.sleep(0.1)

    # Start packet generator
    generator_thread = threading.Thread(target=packet_generator, name="PacketGenerator")
    generator_thread.start()

    # Let it run for a while
    time.sleep(10)

    # Stop everything
    switch.stop()
    generator_thread.join()

    logger.info("Event coordination example completed!")


# ============================================================================
# 5. THREADING WITH TIMERS
# ============================================================================


def timer_example():
    """Example of using threading.Timer for periodic tasks"""

    def periodic_task(task_name: str):
        """A task that runs periodically"""
        logger.info(f"Executing {task_name} at {time.time()}")

        # Schedule the next execution
        if hasattr(periodic_task, "running") and periodic_task.running:
            timer = threading.Timer(2.0, periodic_task, args=(task_name,))
            timer.start()

    # Start periodic tasks
    periodic_task.running = True

    # Start two different periodic tasks
    timer1 = threading.Timer(1.0, periodic_task, args=("Task-A",))
    timer2 = threading.Timer(1.5, periodic_task, args=("Task-B",))

    timer1.start()
    timer2.start()

    # Let them run for a while
    time.sleep(10)

    # Stop periodic tasks
    periodic_task.running = False

    logger.info("Timer example completed!")


# ============================================================================
# 6. THREADING BEST PRACTICES
# ============================================================================


def threading_best_practices():
    """Demonstrate threading best practices"""

    # 1. Always use locks for shared data
    shared_counter = 0
    counter_lock = threading.Lock()

    def safe_increment():
        nonlocal shared_counter
        with counter_lock:
            shared_counter += 1
            logger.info(f"Counter incremented to: {shared_counter}")

    # 2. Use daemon threads for background tasks
    def background_task():
        while True:
            logger.info("Background task running...")
            time.sleep(1)

    # Create daemon thread (will stop when main thread stops)
    daemon_thread = threading.Thread(target=background_task, daemon=True)
    daemon_thread.start()

    # 3. Use thread pools for limited resources
    from concurrent.futures import ThreadPoolExecutor

    def worker_task(task_id: int):
        logger.info(f"Worker {task_id} starting")
        time.sleep(1)
        logger.info(f"Worker {task_id} finished")
        return f"Result-{task_id}"

    # Use thread pool
    with ThreadPoolExecutor(max_workers=3) as executor:
        futures = [executor.submit(worker_task, i) for i in range(5)]
        results = [future.result() for future in futures]
        logger.info(f"Thread pool results: {results}")

    # 4. Proper thread cleanup
    def cleanup_example():
        threads = []

        # Create threads
        for i in range(3):
            thread = threading.Thread(target=lambda: time.sleep(1))
            threads.append(thread)
            thread.start()

        # Wait for all threads to complete
        for thread in threads:
            thread.join()

        logger.info("All threads cleaned up properly")

    cleanup_example()


# ============================================================================
# 7. COMMON THREADING PROBLEMS AND SOLUTIONS
# ============================================================================


def threading_problems_and_solutions():
    """Demonstrate common threading problems and solutions"""

    # Problem 1: Race Condition
    def race_condition_example():
        counter = 0

        def unsafe_increment():
            nonlocal counter
            temp = counter
            time.sleep(0.001)  # Simulate work
            counter = temp + 1

        # Create threads that cause race condition
        threads = []
        for _ in range(10):
            thread = threading.Thread(target=unsafe_increment)
            threads.append(thread)
            thread.start()

        for thread in threads:
            thread.join()

        logger.info(f"Race condition result: {counter} (should be 10)")

    # Solution 1: Use locks
    def safe_increment_example():
        counter = 0
        lock = threading.Lock()

        def safe_increment():
            nonlocal counter
            with lock:
                temp = counter
                time.sleep(0.001)  # Simulate work
                counter = temp + 1

        # Create threads with proper synchronization
        threads = []
        for _ in range(10):
            thread = threading.Thread(target=safe_increment)
            threads.append(thread)
            thread.start()

        for thread in threads:
            thread.join()

        logger.info(f"Safe increment result: {counter} (should be 10)")

    # Problem 2: Deadlock
    def deadlock_example():
        lock1 = threading.Lock()
        lock2 = threading.Lock()

        def worker1():
            lock1.acquire()
            logger.info("Worker1 acquired lock1")
            time.sleep(0.1)
            lock2.acquire()  # This will cause deadlock
            logger.info("Worker1 acquired lock2")
            lock2.release()
            lock1.release()

        def worker2():
            lock2.acquire()
            logger.info("Worker2 acquired lock2")
            time.sleep(0.1)
            lock1.acquire()  # This will cause deadlock
            logger.info("Worker2 acquired lock1")
            lock1.release()
            lock2.release()

        # Start threads (this will deadlock)
        thread1 = threading.Thread(target=worker1)
        thread2 = threading.Thread(target=worker2)

        thread1.start()
        thread2.start()

        # Wait with timeout to avoid hanging
        thread1.join(timeout=2)
        thread2.join(timeout=2)

        if thread1.is_alive() or thread2.is_alive():
            logger.warning("Deadlock detected!")

    # Solution 2: Use context managers and proper lock ordering
    def safe_lock_example():
        lock1 = threading.Lock()
        lock2 = threading.Lock()

        def safe_worker1():
            with lock1:
                logger.info("SafeWorker1 acquired lock1")
                time.sleep(0.1)
                with lock2:
                    logger.info("SafeWorker1 acquired lock2")

        def safe_worker2():
            with lock1:  # Same order as worker1
                logger.info("SafeWorker2 acquired lock1")
                time.sleep(0.1)
                with lock2:
                    logger.info("SafeWorker2 acquired lock2")

        # Start threads (no deadlock)
        thread1 = threading.Thread(target=safe_worker1)
        thread2 = threading.Thread(target=safe_worker2)

        thread1.start()
        thread2.start()

        thread1.join()
        thread2.join()

        logger.info("Safe lock example completed without deadlock")

    # Run examples
    logger.info("=== Race Condition Example ===")
    race_condition_example()

    logger.info("=== Safe Increment Example ===")
    safe_increment_example()

    logger.info("=== Deadlock Example ===")
    deadlock_example()

    logger.info("=== Safe Lock Example ===")
    safe_lock_example()


# ============================================================================
# MAIN FUNCTION - RUN ALL EXAMPLES
# ============================================================================


def main():
    """Run all threading examples"""

    logger.info("🧵 THREADING TUTORIAL - RASPBERRY PI NETWORK SWITCH EXAMPLES")
    logger.info("=" * 70)

    # 1. Basic Threading
    logger.info("\n1️⃣ BASIC THREADING EXAMPLE")
    basic_threading_example()

    # 2. Shared Data
    logger.info("\n2️⃣ SHARED DATA EXAMPLE")
    shared_data_example()

    # 3. Producer-Consumer
    logger.info("\n3️⃣ PRODUCER-CONSUMER EXAMPLE")
    producer_consumer_example()

    # 4. Event Coordination
    logger.info("\n4️⃣ EVENT COORDINATION EXAMPLE")
    event_coordination_example()

    # 5. Timers
    logger.info("\n5️⃣ TIMER EXAMPLE")
    timer_example()

    # 6. Best Practices
    logger.info("\n6️⃣ BEST PRACTICES EXAMPLE")
    threading_best_practices()

    # 7. Problems and Solutions
    logger.info("\n7️⃣ PROBLEMS AND SOLUTIONS EXAMPLE")
    threading_problems_and_solutions()

    logger.info("\n✅ THREADING TUTORIAL COMPLETED!")
    logger.info("Key takeaways:")
    logger.info("- Always use locks for shared data")
    logger.info("- Use queues for producer-consumer patterns")
    logger.info("- Use events for thread coordination")
    logger.info("- Avoid race conditions and deadlocks")
    logger.info("- Clean up threads properly")


if __name__ == "__main__":
    main()
