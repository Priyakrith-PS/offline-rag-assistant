import pickle  # <--- using standard python serialization
from typing import Any, Iterator, Optional, Sequence, Tuple
from sqlalchemy import text, Connection
from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.base import BaseCheckpointSaver, Checkpoint, CheckpointMetadata, CheckpointTuple

class MSSQLSaver(BaseCheckpointSaver):
    def __init__(self, conn: Connection):
        super().__init__()
        self.conn = conn

    def get_tuple(self, config: RunnableConfig) -> Optional[CheckpointTuple]:
        thread_id = config["configurable"]["thread_id"]
        checkpoint_id = config["configurable"].get("checkpoint_id")
        checkpoint_ns = config["configurable"].get("checkpoint_ns", "")

        if checkpoint_id:
            query = text("""
                SELECT [checkpoint], parent_checkpoint_id, [metadata]
                FROM checkpoints 
                WHERE thread_id = :tid AND checkpoint_id = :cid AND checkpoint_ns = :ns
            """)
            result = self.conn.execute(query, {"tid": thread_id, "cid": checkpoint_id, "ns": checkpoint_ns}).first()
        else:
            query = text("""
                SELECT TOP 1 [checkpoint], parent_checkpoint_id, [metadata], checkpoint_id 
                FROM checkpoints 
                WHERE thread_id = :tid AND checkpoint_ns = :ns 
                ORDER BY created_at DESC
            """)
            result = self.conn.execute(query, {"tid": thread_id, "ns": checkpoint_ns}).first()

        if not result:
            return None

        # Use pickle to load the binary data back into Python objects
        checkpoint = pickle.loads(result.checkpoint)
        metadata = pickle.loads(result.metadata)
        
        parent_id = result.parent_checkpoint_id
        final_checkpoint_id = checkpoint_id if checkpoint_id else result.checkpoint_id

        return CheckpointTuple(config, checkpoint, metadata, (final_checkpoint_id,), parent_id)

    def put(self, config: RunnableConfig, checkpoint: Checkpoint, metadata: CheckpointMetadata, new_versions):
        thread_id = config["configurable"]["thread_id"]
        checkpoint_ns = config["configurable"].get("checkpoint_ns", "")
        checkpoint_id = checkpoint["id"]
        parent_checkpoint_id = config["configurable"].get("checkpoint_id")

        # Use pickle to convert Python objects to binary
        checkpoint_blob = pickle.dumps(checkpoint)
        metadata_blob = pickle.dumps(metadata)

        query = text("""
            MERGE checkpoints AS target
            USING (SELECT :tid AS thread_id, :ns AS checkpoint_ns, :cid AS checkpoint_id) AS source
            ON (target.thread_id = source.thread_id AND target.checkpoint_ns = source.checkpoint_ns AND target.checkpoint_id = source.checkpoint_id)
            WHEN MATCHED THEN
                UPDATE SET [checkpoint] = :blob, [metadata] = :meta, parent_checkpoint_id = :pid
            WHEN NOT MATCHED THEN
                INSERT (thread_id, checkpoint_ns, checkpoint_id, parent_checkpoint_id, [checkpoint], [metadata])
                VALUES (:tid, :ns, :cid, :pid, :blob, :meta);
        """)
        
        self.conn.execute(query, {
            "tid": thread_id,
            "ns": checkpoint_ns,
            "cid": checkpoint_id,
            "pid": parent_checkpoint_id,
            "blob": checkpoint_blob,
            "meta": metadata_blob
        })
        self.conn.commit()
            
        return {
            "configurable": {
                "thread_id": thread_id,
                "checkpoint_id": checkpoint_id,
                "checkpoint_ns": checkpoint_ns
            }
        }

    def put_writes(self, config: RunnableConfig, writes: Sequence[Tuple[str, Any]], task_id: str):
        pass

    def list(self, config: Optional[RunnableConfig], *, filter: Optional[dict] = None, before: Optional[RunnableConfig] = None, limit: Optional[int] = None) -> Iterator[CheckpointTuple]:
        pass