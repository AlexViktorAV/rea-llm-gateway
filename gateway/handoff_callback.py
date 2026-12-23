"""LiteLLM hook: commit the handoff files every N requests and after a provider fallback."""
import asyncio, subprocess, sys
from pathlib import Path
from litellm.integrations.custom_logger import CustomLogger

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "handoff_sync.py"

class Handoff(CustomLogger):
    def __init__(self):
        super().__init__()
        self.lock = asyncio.Lock()

    async def _sync(self, flag):
        async with self.lock:
            try:
                await asyncio.to_thread(subprocess.run, [sys.executable, str(SCRIPT), flag], timeout=60)
            except Exception as e:
                print(f"handoff sync failed: {type(e).__name__}")

    async def async_log_success_event(self, kwargs, response_obj, start_time, end_time):
        await self._sync("--step")

    async def log_success_fallback_event(self, original_model_group, kwargs, original_exception):
        print(f"fallback used for {original_model_group}")
        await self._sync("--force")

    async def log_failure_fallback_event(self, original_model_group, kwargs, original_exception):
        print(f"all fallbacks failed for {original_model_group}")
        await self._sync("--force")

handler = Handoff()
