#!/usr/bin/env python3
"""
LLM Training Example using Raspberry Pi Network Switch
Demonstrates distributed training with optimized networking
"""

import os
import sys
import time
import logging
import argparse
import subprocess
from typing import List, Dict, Optional
import yaml
import torch
import torch.distributed as dist
import torch.nn as nn
import torch.optim as optim
from torch.nn.parallel import DistributedDataParallel as DDP
from torch.utils.data import DataLoader, Dataset

# Add the src directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), "..", "src"))

from network.llm_optimizer import LLMOptimizer

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SimpleTransformer(nn.Module):
    """Simple transformer model for demonstration"""

    def __init__(
        self,
        vocab_size: int = 10000,
        d_model: int = 512,
        nhead: int = 8,
        num_layers: int = 6,
    ):
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, d_model)
        self.transformer = nn.Transformer(
            d_model=d_model,
            nhead=nhead,
            num_enc_layers=num_layers,
            num_dec_layers=num_layers,
            dim_feedforward=2048,
            dropout=0.1,
        )
        self.output_layer = nn.Linear(d_model, vocab_size)

    def forward(self, src, tgt):
        src = self.embedding(src).transpose(0, 1)
        tgt = self.embedding(tgt).transpose(0, 1)
        output = self.transformer(src, tgt)
        return self.output_layer(output.transpose(0, 1))


class DummyDataset(Dataset):
    """Dummy dataset for demonstration"""

    def __init__(self, size: int = 1000, seq_len: int = 128):
        self.size = size
        self.seq_len = seq_len
        self.vocab_size = 10000

    def __len__(self):
        return self.size

    def __getitem__(self, idx):
        # Generate random sequences
        src = torch.randint(0, self.vocab_size, (self.seq_len,))
        tgt = torch.randint(0, self.vocab_size, (self.seq_len,))
        return src, tgt


class LLMTrainer:
    """Distributed LLM trainer with network optimization"""

    def __init__(self, config_path: str = "config/llm_performance.yaml"):
        self.config = self._load_config(config_path)
        self.optimizer = LLMOptimizer(config_path)
        self.world_size = 0
        self.rank = 0
        self.local_rank = 0

    def _load_config(self, config_path: str) -> dict:
        """Load training configuration"""
        try:
            with open(config_path, "r") as f:
                return yaml.safe_load(f)
        except FileNotFoundError:
            logger.warning(f"Config not found: {config_path}, using defaults")
            return self._get_default_config()

    def _get_default_config(self) -> dict:
        """Default training configuration"""
        return {
            "training": {
                "batch_size": 16,
                "epochs": 10,
                "learning_rate": 0.001,
                "gradient_accumulation_steps": 4,
                "checkpoint_interval": 5,
            },
            "model": {"vocab_size": 10000, "d_model": 512, "nhead": 8, "num_layers": 6},
            "data": {"dataset_size": 1000, "sequence_length": 128, "num_workers": 2},
        }

    def setup_distributed_training(
        self, world_size: int, rank: int, master_addr: str, master_port: str
    ):
        """Setup distributed training environment"""
        try:
            # Set environment variables
            os.environ["MASTER_ADDR"] = master_addr
            os.environ["MASTER_PORT"] = master_port
            os.environ["WORLD_SIZE"] = str(world_size)
            os.environ["RANK"] = str(rank)

            # Initialize distributed training
            dist.init_process_group(
                backend="nccl" if torch.cuda.is_available() else "gloo",
                rank=rank,
                world_size=world_size,
            )

            self.world_size = world_size
            self.rank = rank

            logger.info(f"Distributed training initialized: rank {rank}/{world_size}")
            return True

        except Exception as e:
            logger.error(f"Failed to setup distributed training: {e}")
            return False

    def optimize_system_for_training(self):
        """Apply LLM-specific system optimizations"""
        try:
            logger.info("Applying LLM system optimizations...")

            # Apply network and system optimizations
            success = self.optimizer.optimize_for_llm()

            if success:
                logger.info("System optimization completed successfully")

                # Get optimization status
                status = self.optimizer.get_llm_optimization_status()
                logger.info(f"Optimization status: {status}")

                return True
            else:
                logger.error("System optimization failed")
                return False

        except Exception as e:
            logger.error(f"System optimization failed: {e}")
            return False

    def create_model(self) -> nn.Module:
        """Create and wrap model for distributed training"""
        try:
            model_config = self.config.get("model", {})

            # Create model
            model = SimpleTransformer(
                vocab_size=model_config.get("vocab_size", 10000),
                d_model=model_config.get("d_model", 512),
                nhead=model_config.get("nhead", 8),
                num_layers=model_config.get("num_layers", 6),
            )

            # Move to device
            device = torch.device(
                f"cuda:{self.local_rank}" if torch.cuda.is_available() else "cpu"
            )
            model = model.to(device)

            # Wrap with DDP if distributed
            if self.world_size > 1:
                model = DDP(
                    model,
                    device_ids=[self.local_rank] if torch.cuda.is_available() else None,
                )

            logger.info(f"Model created on device: {device}")
            return model

        except Exception as e:
            logger.error(f"Failed to create model: {e}")
            raise

    def create_dataloader(self) -> DataLoader:
        """Create distributed dataloader"""
        try:
            data_config = self.config.get("data", {})
            training_config = self.config.get("training", {})

            # Create dataset
            dataset = DummyDataset(
                size=data_config.get("dataset_size", 1000),
                seq_len=data_config.get("sequence_length", 128),
            )

            # Create sampler for distributed training
            if self.world_size > 1:
                sampler = torch.utils.data.distributed.DistributedSampler(
                    dataset, num_replicas=self.world_size, rank=self.rank
                )
            else:
                sampler = None

            # Create dataloader
            dataloader = DataLoader(
                dataset,
                batch_size=training_config.get("batch_size", 16),
                sampler=sampler,
                shuffle=(sampler is None),
                num_workers=data_config.get("num_workers", 2),
                pin_memory=torch.cuda.is_available(),
            )

            logger.info(f"DataLoader created with {len(dataset)} samples")
            return dataloader

        except Exception as e:
            logger.error(f"Failed to create dataloader: {e}")
            raise

    def train_model(self, model: nn.Module, dataloader: DataLoader):
        """Train the model with distributed training"""
        try:
            training_config = self.config.get("training", {})

            # Setup optimizer and loss
            optimizer = optim.AdamW(
                model.parameters(), lr=training_config.get("learning_rate", 0.001)
            )
            criterion = nn.CrossEntropyLoss()

            # Training loop
            model.train()
            total_steps = 0

            for epoch in range(training_config.get("epochs", 10)):
                if hasattr(dataloader.sampler, "set_epoch"):
                    dataloader.sampler.set_epoch(epoch)

                epoch_loss = 0.0
                num_batches = 0

                for batch_idx, (src, tgt) in enumerate(dataloader):
                    # Move to device
                    device = next(model.parameters()).device
                    src = src.to(device)
                    tgt = tgt.to(device)

                    # Forward pass
                    optimizer.zero_grad()
                    output = model(src, tgt[:, :-1])  # Remove last token from target

                    # Calculate loss
                    loss = criterion(
                        output.reshape(-1, output.size(-1)),
                        tgt[:, 1:].reshape(-1),  # Remove first token from target
                    )

                    # Backward pass
                    loss.backward()
                    optimizer.step()

                    epoch_loss += loss.item()
                    num_batches += 1
                    total_steps += 1

                    # Log progress
                    if batch_idx % 10 == 0:
                        logger.info(
                            f"Epoch {epoch}, Batch {batch_idx}, Loss: {loss.item():.4f}"
                        )

                # Log epoch results
                avg_loss = epoch_loss / num_batches
                logger.info(f"Epoch {epoch} completed. Average loss: {avg_loss:.4f}")

                # Checkpoint
                if (epoch + 1) % training_config.get("checkpoint_interval", 5) == 0:
                    self._save_checkpoint(model, optimizer, epoch, avg_loss)

            logger.info("Training completed successfully")

        except Exception as e:
            logger.error(f"Training failed: {e}")
            raise

    def _save_checkpoint(
        self, model: nn.Module, optimizer: optim.Optimizer, epoch: int, loss: float
    ):
        """Save training checkpoint"""
        try:
            checkpoint_dir = "checkpoints"
            os.makedirs(checkpoint_dir, exist_ok=True)

            checkpoint = {
                "epoch": epoch,
                "model_state_dict": model.state_dict(),
                "optimizer_state_dict": optimizer.state_dict(),
                "loss": loss,
                "config": self.config,
            }

            checkpoint_path = os.path.join(
                checkpoint_dir, f"checkpoint_epoch_{epoch}.pt"
            )
            torch.save(checkpoint, checkpoint_path)

            logger.info(f"Checkpoint saved: {checkpoint_path}")

        except Exception as e:
            logger.warning(f"Failed to save checkpoint: {e}")

    def cleanup(self):
        """Cleanup distributed training"""
        try:
            if dist.is_initialized():
                dist.destroy_process_group()
            logger.info("Distributed training cleaned up")
        except Exception as e:
            logger.warning(f"Cleanup failed: {e}")


def main():
    """Main training function"""
    parser = argparse.ArgumentParser(
        description="Distributed LLM Training on Raspberry Pi"
    )
    parser.add_argument("--world-size", type=int, default=1, help="Number of nodes")
    parser.add_argument("--rank", type=int, default=0, help="Node rank")
    parser.add_argument(
        "--master-addr", type=str, default="localhost", help="Master node address"
    )
    parser.add_argument(
        "--master-port", type=str, default="12355", help="Master node port"
    )
    parser.add_argument(
        "--config", type=str, default="config/llm_performance.yaml", help="Config file"
    )
    parser.add_argument(
        "--optimize-only", action="store_true", help="Only run optimization"
    )

    args = parser.parse_args()

    try:
        # Create trainer
        trainer = LLMTrainer(args.config)

        # Optimize system
        if not trainer.optimize_system_for_training():
            logger.error("System optimization failed")
            return

        if args.optimize_only:
            logger.info("System optimization completed. Exiting.")
            return

        # Setup distributed training
        if args.world_size > 1:
            if not trainer.setup_distributed_training(
                args.world_size, args.rank, args.master_addr, args.master_port
            ):
                logger.error("Failed to setup distributed training")
                return

        # Create model and dataloader
        model = trainer.create_model()
        dataloader = trainer.create_dataloader()

        # Train model
        trainer.train_model(model, dataloader)

        # Cleanup
        trainer.cleanup()

        logger.info("Training completed successfully!")

    except Exception as e:
        logger.error(f"Training failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
