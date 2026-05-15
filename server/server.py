import asyncio
import os

from aioquic.asyncio import serve
from aioquic.asyncio.protocol import QuicConnectionProtocol
from aioquic.quic.configuration import QuicConfiguration
from aioquic.quic.events import StreamDataReceived


class ComputeServerProtocol(QuicConnectionProtocol):
    def quic_event_received(self, event):
        if isinstance(event, StreamDataReceived):
            data = event.data.decode("utf-8")

            # Если пришел пустой пакет завершения стрима, игнорируем его
            if not data:
                return

            print(f"[*] Получена задача от клиента: {data}")
            result = f"РЕЗУЛЬТАТ: {data.upper()}".encode("utf-8")

            # Проверяем, не закрыт ли стрим для записи
            stream = self._quic._get_or_create_stream(event.stream_id)
            if stream.sender.buffer_fin is None:
                self._quic.send_stream_data(event.stream_id, result, end_stream=True)
                self.transmit()


async def main():
    configuration = QuicConfiguration(is_client=False)
    configuration.load_cert_chain("server/cert.pem", "server/key.pem")

    print("[*] Запуск QUIC сервера на локалхосте (порт 4433)...")
    await serve(
        "127.0.0.1",
        4433,
        configuration=configuration,
        create_protocol=ComputeServerProtocol,
    )
    await asyncio.Future()  # Сервер работает бесконечно


if __name__ == "__main__":
    asyncio.run(main())
