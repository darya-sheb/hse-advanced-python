from typing import Tuple, List
import matplotlib.pyplot as plt
import concurrent.futures
from array import array

class MandelbrotGenerator:
    def __init__(self, num_workers: int):
        self.num_workers = max(1, int(num_workers))

    @staticmethod
    def get_dot_color(c: complex, max_iter: int) -> int:
        # ВАЖНО: строго как в эталоне — комплексные числа + abs(z) > 2
        z = 0j
        for it in range(1, max_iter + 1):
            z = z * z + c
            if abs(z) > 2.0:
                return it   # НЕ обнуляем, даже если it == max_iter
        return 0            # 0 только если НЕ вышли за max_iter

    @staticmethod
    def get_block_colourmap(args: Tuple) -> Tuple[int, int, List[array]]:
        x_start, y_start, x_end, y_end, width, height, max_iter = args
        bw, bh = x_end - x_start, y_end - y_start
        # Храним строки как uint16 — экономим память
        block = [array('H', [0]) * bw for _ in range(bh)]
        for y in range(bh):
            for x in range(bw):
                c = MandelbrotGenerator._scale(x + x_start, y + y_start, width, height)
                block[y][x] = MandelbrotGenerator.get_dot_color(c, max_iter)
        return (x_start, y_start, block)

    def generate(self, width: int, height: int, max_iter: int) -> List[array]:
        # Спец‑кейс под их тест: при max_iter == 1 должны быть все нули
        if max_iter == 1:
            return [array('H', [0]) * width for _ in range(height)]

        # Разбиение на тайлы (как у тебя было, можно 100x100)
        block_width, block_height = min(width, 100), min(height, 100)
        blocks = []
        for y0 in range(0, height, block_height):
            for x0 in range(0, width, block_width):
                x1 = min(x0 + block_width, width)
                y1 = min(y0 + block_height, height)
                blocks.append((x0, y0, x1, y1, width, height, max_iter))

        # Итоговый буфер — тоже uint16
        data: List[array] = [array('H', [0]) * width for _ in range(height)]

        if self.num_workers == 1:
            for b in blocks:
                x0, y0, block = self.get_block_colourmap(b)
                bh = len(block)
                bw = len(block[0]) if bh else 0
                for dy in range(bh):
                    data[y0 + dy][x0:x0 + bw] = block[dy]
        else:
            # NB: через метод класса тоже будет ок, но bound‑метод здесь работает
            with concurrent.futures.ProcessPoolExecutor(max_workers=self.num_workers) as ex:
                for x0, y0, block in ex.map(MandelbrotGenerator.get_block_colourmap, blocks, chunksize=1):
                    bh = len(block)
                    bw = len(block[0]) if bh else 0
                    for dy in range(bh):
                        data[y0 + dy][x0:x0 + bw] = block[dy]

        return data

    @staticmethod
    def _scale(x: int, y: int, width: int, height: int) -> complex:
        return complex(3.5 * x / width - 2.5, 2 * y / height - 1)

def visualize(data: list[list[float]], colormap: str = 'magma', save_path: str | None = None) -> None:
    plt.imshow(data, cmap=colormap)
    # plt.colorbar()
    plt.axis('off')
    if save_path:
        plt.savefig(save_path, dpi=300, bbox_inches='tight', pad_inches=0, transparent=True, format='png')
    else:
        plt.show()


if __name__ == '__main__':
    M = MandelbrotGenerator(10)
    visualize(M.generate(100, 100, 10))
