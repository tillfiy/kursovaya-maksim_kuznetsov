import json

import aio_pika

from app import config

QUEUE_NAME = "maksim_kuznetsov.summary"


async def publish(update_id):
    connection = await aio_pika.connect(config.AMQP_URL, timeout=3)
    async with connection:
        channel = await connection.channel(on_return_raises=True)
        await channel.declare_queue(QUEUE_NAME, durable=True)
        await channel.default_exchange.publish(
            aio_pika.Message(
                body=json.dumps({"update_id": str(update_id)}).encode(),
                delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
            ),
            routing_key=QUEUE_NAME,
            timeout=3,
        )
