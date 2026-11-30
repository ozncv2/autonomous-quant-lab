import hashlib
import json
import os
import secrets
import tempfile
from pathlib import Path


async def _run_native_smoke():
    root = Path.cwd().resolve()
    source = root / "workflows" / "native_smoke.py"
    if source.parent.is_symlink() or source.is_symlink() or not source.is_file():
        raise RuntimeError("native_smoke_source_missing")
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    nonce = secrets.token_hex(16)
    phase("Native smoke")
    result = await agent(
        'Return exactly {"ready":true,"nonce":"' + nonce + '"} through finish. Do not call any other tool, read files, run commands, or write files.',
        schema={
            "type": "object",
            "properties": {"ready": {"const": True}, "nonce": {"const": nonce}},
            "required": ["ready", "nonce"],
            "additionalProperties": False,
        },
        role="Native smoke",
        type_name="self",
        workspace="inherit",
        model="inherit",
    )
    if result != {"ready": True, "nonce": nonce}:
        raise RuntimeError("native_smoke_result_mismatch")
    directory = root / "outbox"
    if directory.is_symlink():
        raise RuntimeError("native_smoke_output_symlink")
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / "native_smoke.json"
    if target.is_symlink():
        raise RuntimeError("native_smoke_receipt_symlink")
    receipt = {
        "source": "workflow_return",
        "terminal_state": "completed",
        "conversation_id": str(CONVERSATION_ID),
        "workflow_sha256": source_hash,
        "nonce_sha256": hashlib.sha256(nonce.encode("utf-8")).hexdigest(),
        "model_verified": False,
        "permissions_verified": False,
    }
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=directory, prefix=".smoke-", delete=False) as stream:
            temporary = Path(stream.name)
            json.dump(receipt, stream, sort_keys=True, separators=(",", ":"), allow_nan=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(str(temporary), str(target))
        temporary = None
    finally:
        if temporary is not None:
            try:
                temporary.unlink()
            except FileNotFoundError:
                pass
    log("native_smoke_completed", str(CONVERSATION_ID), receipt["workflow_sha256"])
    del result, nonce


await _run_native_smoke()
