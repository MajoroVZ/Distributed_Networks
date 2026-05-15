from multiprocessing.managers import BaseManager

from Pyfhel import PyCtxt, Pyfhel


class QueueManager(BaseManager):
    pass


QueueManager.register("get_task_queue")
QueueManager.register("get_result_queue")


def start_worker():
    m = QueueManager(address=("127.0.0.1", 5000), authkey=b"secret_password")
    m.connect()

    tasks = m.get_task_queue()
    results = m.get_result_queue()

    # Получаем пакет данных
    payload = tasks.get()

    # 1. Восстанавливаем среду вычислений
    HE_worker = Pyfhel()
    HE_worker.from_bytes_context(payload["context"])
    HE_worker.from_bytes_public_key(payload["pk"])
    HE_worker.from_bytes_relin_key(payload["rlk"])

    # 2. Восстанавливаем зашифрованное число
    cx = PyCtxt(pyfhel=HE_worker, bytestring=payload["data"])

    print("Worker: выполняю операцию (x + 10) * 2 в зашифрованном виде...")

    # Вычисления!
    cx += 10  # Гомоморфное сложение
    cx *= 2  # Гомоморфное умножение

    # Отправляем обратно только зашифрованные байты
    results.put(cx.to_bytes())
    print("Worker: результат отправлен.")


if __name__ == "__main__":
    start_worker()
