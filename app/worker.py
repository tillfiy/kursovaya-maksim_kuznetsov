import asyncio
import json
from uuid import UUID

import aio_pika
import psycopg
from psycopg.rows import dict_row

from app import config, summary
from app.summary_queue import QUEUE_NAME


def finish_update(update_id):
    with psycopg.connect(config.DATABASE_URL, row_factory=dict_row,
                         options=f"-c search_path={config.DB_SCHEMA}") as conn:
        update, applied = summary.finish_update(conn, update_id)
    if applied:
        print(f"Заявка {update['ticket_id']}: сводка готова, {update_id}", flush=True)
    elif update is not None:
        print(f"Заявка {update['ticket_id']}: повтор пропущен, {update_id}", flush=True)


async def handle_message(message):
    try:
        update_id = UUID(json.loads(message.body)["update_id"])
    except (ValueError, KeyError, TypeError, AttributeError):
        await message.reject(requeue=False)
        return

    async with message.process(requeue=True):
        try:
            await asyncio.to_thread(finish_update, update_id)
        except psycopg.Error:
            await asyncio.sleep(1)
            raise


async def main():
    connection = await aio_pika.connect_robust(config.AMQP_URL)
    async with connection:
        channel = await connection.channel()
        await channel.set_qos(prefetch_count=1)
        queue = await channel.declare_queue(QUEUE_NAME, durable=True)
        await queue.consume(handle_message)
        await asyncio.Future()


if __name__ == "__main__":
    asyncio.run(main())
