import queue
import threading
from multiprocessing.managers import BaseManager

import numpy as np
from Pyfhel import PyCtxt, Pyfhel

# 1. Инициализация HE
HE = Pyfhel()
HE.contextGen(scheme="bfv", n=4096, t=65537)
HE.keyGen()
HE.relinKeyGen()

# Сохраняем настройки для передачи
context_bytes = HE.to_bytes_context()
public_key_bytes = HE.to_bytes_public_key()
relin_key_bytes = HE.to_bytes_relin_key()

task_queue = queue.Queue()
result_queue = queue.Queue()


class QueueManager(BaseManager):
    pass


QueueManager.register("get_task_queue", callable=lambda: task_queue)
QueueManager.register("get_result_queue", callable=lambda: result_queue)

if __name__ == "__main__":
    manager = QueueManager(address=("0.0.0.0", 5000), authkey=b"secret_password")
    server = manager.get_server()
    print("Master (Pyfhel) запущен...")

    # ВАЖНО: Оборачиваем число в numpy array с типом int64
    integer_to_encrypt = np.array([7], dtype=np.int64)

    # Теперь Pyfhel корректно считает буфер
    ciphertext = HE.encryptInt(integer_to_encrypt)
    ciphertext_bytes = ciphertext.to_bytes()

    payload = {
        "context": context_bytes,
        "pk": public_key_bytes,
        "rlk": relin_key_bytes,
        "data": ciphertext_bytes,
    }

    task_queue.put(payload)
    print(f"Зашифрованный вектор {integer_to_encrypt} отправлен.")

    # Запуск сервера в потоке
    threading.Thread(target=server.serve_forever, daemon=True).start()

    print("Ожидание ответа от Worker...")
    res_bytes = result_queue.get()

    # Дешифровка
    res_ctxt = PyCtxt(pyfhel=HE, bytestring=res_bytes)

    # decryptInt вернет массив numpy
    decrypted_vector = HE.decryptInt(res_ctxt)

    print(f"--- РЕЗУЛЬТАТ РАСШИФРОВКИ: {decrypted_vector[0]} ---")
