import asyncio


class Worker:
    def __init__(self):
        self.available = asyncio.Semaphore(1)

    async def export(self, render):
        await self.available.acquire()
        try:
            result = await render()
        except Exception:
            self.available.release()
            raise
        self.available.release()
        return result
