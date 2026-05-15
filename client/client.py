import asyncio

from aioquic.asyncio import connect
from aioquic.quic.configuration import QuicConfiguration
from aioquic.quic.events import StreamDataReceived


async def run_client():
    # Настраиваем клиента (отключаем проверку сертификата для локальных тестов)
    configuration = QuicConfiguration(is_client=True, verify_mode=False)

    async with connect("127.0.0.1", 4433, configuration=configuration) as protocol:
        # Создаем новый стрим
        stream_id = protocol._quic.get_next_available_stream_id()

        task_data = b"Hello QUIC! Please compute this."
        print(f"[*] Отправка данных: {task_data}")

        # Отправляем данные и закрываем стрим на запись
        protocol._quic.send_stream_data(stream_id, task_data, end_stream=False)
        protocol.transmit()

        # Ждем ответ
        waiter = protocol._loop.create_future()

        # Перехватываем событие получения данных
        original_event_received = protocol.quic_event_received

        def patched_event_received(event):
            if isinstance(event, StreamDataReceived) and event.stream_id == stream_id:
                waiter.set_result(event.data)
            original_event_received(event)

        protocol.quic_event_received = patched_event_received

        result = await waiter
        print(f"[*] Ответ от сервера: {result.decode('utf-8')}")


if __name__ == "__main__":
    asyncio.run(run_client())
