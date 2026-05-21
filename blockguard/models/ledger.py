"""
BlockGuard Ledger Model.

Encapsulates all SQL queries related to the immutable asset ledger.
All business logic resides in the service layer; this module is
purely responsible for data access and persistence.
"""
import sqlite3
from dataclasses import dataclass, field
from typing import Optional
from blockguard.database import get_db


@dataclass
class LedgerAsset:
    """Represents a single asset record on the BlockGuard ledger.

    Attributes:
        filename: The original name of the registered file.
        originating_node_hash: SHA-256 of the raw file bytes; serves as the unique block ID.
        previous_block_hash: Hash of the preceding block, forming the chain.
        owner: Name of the content creator who registered the asset.
        perceptual_hash: pHash fingerprint (images only).
        content_hash: SHA-256 of extracted text content (documents only).
        full_text: Raw extracted text (documents only), used for NLP comparison.
        status: Either 'Protected' or 'Infringed'.
        id: Auto-assigned database primary key.
        timestamp: ISO 8601 timestamp string of registration.
    """
    filename: str
    originating_node_hash: str
    previous_block_hash: str
    owner: str
    perceptual_hash: Optional[str] = None
    content_hash: Optional[str] = None
    full_text: str = ""
    status: str = "Protected"
    id: Optional[int] = None
    timestamp: Optional[str] = None


class LedgerModel:
    """Data-access object (DAO) for all ledger table operations."""

    @staticmethod
    def get_last_block_hash() -> str:
        """Retrieve the most recent block's hash to maintain the chain.

        Returns:
            The originating_node_hash of the last inserted block, or the
            sentinel string 'GENESIS_BLOCK' if the ledger is empty.
        """
        with get_db() as db:
            row = db.execute(
                "SELECT originating_node_hash FROM ledger ORDER BY id DESC LIMIT 1"
            ).fetchone()
        return row["originating_node_hash"] if row else "GENESIS_BLOCK"

    @staticmethod
    def insert(asset: LedgerAsset) -> None:
        """Mint a new asset onto the ledger.

        Args:
            asset: A populated LedgerAsset dataclass instance.

        Raises:
            sqlite3.IntegrityError: If the originating_node_hash already exists
                (i.e., this exact file has already been registered).
        """
        with get_db() as db:
            db.execute(
                """
                INSERT INTO ledger
                    (filename, originating_node_hash, perceptual_hash,
                     content_hash, full_text, previous_block_hash, owner)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    asset.filename,
                    asset.originating_node_hash,
                    asset.perceptual_hash,
                    asset.content_hash,
                    asset.full_text,
                    asset.previous_block_hash,
                    asset.owner,
                ),
            )

    @staticmethod
    def get_all_protected() -> list[sqlite3.Row]:
        """Fetch all assets that have not yet been flagged as infringed.

        Returns:
            A list of sqlite3.Row objects for all 'Protected' records.
        """
        with get_db() as db:
            return db.execute(
                "SELECT * FROM ledger WHERE status != 'Infringed'"
            ).fetchall()

    @staticmethod
    def get_all() -> list[sqlite3.Row]:
        """Fetch all ledger records ordered by most recently registered.

        Returns:
            A list of all sqlite3.Row objects, newest first.
        """
        with get_db() as db:
            return db.execute(
                "SELECT * FROM ledger ORDER BY id DESC"
            ).fetchall()

    @staticmethod
    def mark_infringed(record_id: int) -> None:
        """Update a record's status to 'Infringed'.

        Args:
            record_id: The primary key of the asset to flag.
        """
        with get_db() as db:
            db.execute(
                "UPDATE ledger SET status = 'Infringed' WHERE id = ?",
                (record_id,),
            )

    @staticmethod
    def get_analytics() -> dict[str, int]:
        """Count assets by status for the analytics dashboard.

        Returns:
            A dict with 'protected' and 'infringed' integer counts.
        """
        with get_db() as db:
            protected = db.execute(
                "SELECT COUNT(*) AS c FROM ledger WHERE status = 'Protected'"
            ).fetchone()["c"]
            infringed = db.execute(
                "SELECT COUNT(*) AS c FROM ledger WHERE status = 'Infringed'"
            ).fetchone()["c"]
        return {"protected": protected, "infringed": infringed}
