from app.lib.snowflake import IdWorker

SNOWFLAKE_COUNT = 100000


def test_snowflake_generation():
    worker = IdWorker()

    generated = set[int]()
    for _ in range(SNOWFLAKE_COUNT):
        next = worker.generate()
        if next in generated:
            print(generated)
            print(next, worker.id_count)
            raise ValueError("generated a duplicate snowflake")

        generated.add(next)
