"""
Checkpoint manager for resumable scraping.
Handles saving and loading scraping progress to enable resume after interruptions.
"""
import json
import logging
import shutil
from pathlib import Path
from typing import Optional

import config
from models import CheckpointState


class CheckpointManager:
    """Manages checkpoint state for resumable scraping."""

    def __init__(self, checkpoint_file: Path = config.CHECKPOINT_FILE):
        """
        Initialize checkpoint manager.

        Args:
            checkpoint_file: Path to checkpoint JSON file
        """
        self.checkpoint_file = checkpoint_file
        self.backup_file = checkpoint_file.parent / f"{checkpoint_file.stem}_backup.json"

    def save_checkpoint(self, state: CheckpointState):
        """
        Save checkpoint state to file with backup.

        Args:
            state: Current scraping state
        """
        try:
            # Backup existing checkpoint if it exists
            if self.checkpoint_file.exists():
                shutil.copy(self.checkpoint_file, self.backup_file)
                logging.debug("Created checkpoint backup")

            # Save new checkpoint
            with open(self.checkpoint_file, 'w') as f:
                json.dump(state.to_dict(), f, indent=2)

            logging.info(
                f"Checkpoint saved: city_index={state.last_completed_city_index}, "
                f"unique_businesses={state.unique_businesses}"
            )

        except Exception as e:
            logging.error(f"Failed to save checkpoint: {e}")
            raise

    def load_checkpoint(self) -> Optional[CheckpointState]:
        """
        Load checkpoint state from file.

        Returns:
            CheckpointState if exists and valid, None otherwise
        """
        if not self.checkpoint_file.exists():
            logging.info("No checkpoint file found, starting fresh")
            return None

        try:
            with open(self.checkpoint_file, 'r') as f:
                data = json.load(f)

            # Validate required fields
            required_fields = ['last_completed_city_index', 'scraped_phone_numbers']
            for field in required_fields:
                if field not in data:
                    logging.warning(f"Checkpoint missing required field: {field}")
                    return self._try_load_backup()

            state = CheckpointState.from_dict(data)
            logging.info(
                f"Checkpoint loaded: resuming from city_index={state.get_next_city_index()}, "
                f"already scraped {state.unique_businesses} unique businesses"
            )

            return state

        except json.JSONDecodeError as e:
            logging.error(f"Checkpoint file corrupted: {e}")
            return self._try_load_backup()

        except Exception as e:
            logging.error(f"Failed to load checkpoint: {e}")
            return None

    def _try_load_backup(self) -> Optional[CheckpointState]:
        """
        Attempt to load from backup checkpoint.

        Returns:
            CheckpointState from backup or None
        """
        if not self.backup_file.exists():
            logging.warning("No backup checkpoint available")
            return None

        try:
            logging.info("Attempting to load from backup checkpoint...")
            with open(self.backup_file, 'r') as f:
                data = json.load(f)

            state = CheckpointState.from_dict(data)
            logging.info("Successfully loaded from backup checkpoint")

            # Restore backup as main checkpoint
            shutil.copy(self.backup_file, self.checkpoint_file)

            return state

        except Exception as e:
            logging.error(f"Failed to load backup checkpoint: {e}")
            return None

    def clear_checkpoint(self):
        """
        Delete checkpoint and backup files (call after successful completion).
        """
        try:
            if self.checkpoint_file.exists():
                self.checkpoint_file.unlink()
                logging.info("Checkpoint file deleted")

            if self.backup_file.exists():
                self.backup_file.unlink()
                logging.info("Backup checkpoint file deleted")

        except Exception as e:
            logging.error(f"Failed to clear checkpoint files: {e}")

    def checkpoint_exists(self) -> bool:
        """
        Check if checkpoint file exists.

        Returns:
            True if checkpoint exists, False otherwise
        """
        return self.checkpoint_file.exists()
