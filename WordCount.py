from Pyro4 import expose
import time

class Solver:
    def __init__(self, workers=None, input_file_name=None, output_file_name=None):
        self.input_file_name = input_file_name
        self.output_file_name = output_file_name
        self.workers = workers
        print("Inited")

    def solve(self):
        print("Job Started")
        print("Workers %d" % len(self.workers))

        # Читаємо вхідний файл
        text = self.read_input()

        # Етап 1: Розподіл даних (Splitting)
        # Текст розбивається на частини за кількістю воркерів
        lines = text.split('\n')
        k = len(self.workers)
        chunk_size = len(lines) // k
        if chunk_size == 0: chunk_size = 1

        mapped = []
        for i in range(k):
            start = i * chunk_size
            # Останній воркер забирає залишок рядків
            end = (i + 1) * chunk_size if i < k - 1 else len(lines)
            chunk = "\n".join(lines[start:end])

            # Етап 2: Map (Паралельна обробка)
            # Відправляємо частину даних на віддалений воркер
            print("Mapping chunk %d to worker %d" % (i, i))
            mapped.append(self.workers[i].mymap(chunk))

        print('Map finished')

        # Етап 3: Reduce (Зведення результатів)
        reduced = self.myreduce(mapped)
        print("Reduce finished. Total unique words: " + str(len(reduced)))

        # Запис результату
        self.write_output(reduced)
        print("Job Finished")

    @staticmethod
    @expose
    def mymap(text):
        """
        Функція Map: виконується на воркері.
        Рахує частоту слів у отриманому фрагменті тексту.
        """
        words = text.split()
        frequency = {}
        for word in words:
            # Очищення слова від розділових знаків та приведення до нижнього регістру
            clean_word = word.strip('.,!?;:()[]"').lower()
            if clean_word:
                frequency[clean_word] = frequency.get(clean_word, 0) + 1
        return frequency

    @staticmethod
    @expose
    def myreduce(mapped):
        """
        Функція Reduce: виконується на головному вузлі.
        Об'єднує результати від усіх воркерів.
        """
        final_count = {}
        for x in mapped:
            # Отримання даних (враховує і проксі-об'єкти, і прямі дані)
            partial = x.value if hasattr(x, 'value') else x
            
            for word, count in partial.items():
                final_count[word] = final_count.get(word, 0) + count
        return final_count

    def read_input(self):
        try:
            with open(self.input_file_name, 'r', encoding='utf-8') as f:
                return f.read()
        except FileNotFoundError:
            print("Warning: input file not found. Using generated data.")
            return "hello world " * 1000

    def write_output(self, output):
        with open(self.output_file_name, 'w') as f:
            for word, count in sorted(output.items(), key=lambda item: item[1], reverse=True):
                f.write("%s: %d\n" % (word, count))

if __name__ == '__main__':
    # Імітація запуску в середовищі PARCS для тестування логіки
    class LocalWorker:
        def mymap(self, chunk):
            return Solver.mymap(chunk)

    # Налаштування кількості воркерів для тесту
    # Змінюйте кількість елементів у списку для тестування масштабованості
    workers = [LocalWorker(), LocalWorker(), LocalWorker(), LocalWorker()] # 4 воркери

    solver = Solver(workers=workers, input_file_name="input.txt", output_file_name="output.txt")

    start_time = time.time()
    solver.solve()
    end_time = time.time()

    print("Time elapsed: %.4f sec" % (end_time - start_time))
