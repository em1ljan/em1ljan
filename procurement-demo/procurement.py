"""Учебная база. Все цены в рублях, предложения вымышлены."""

import sqlite3
from contextlib import closing

RULES = [
    (
        "§ 1. Стоимость заказа",
        "Для сравнения сложите стоимость всех единиц товара и доставку. Выберите минимальную полную стоимость среди предложений, подходящих по сроку.",
        "Как выбрать поставщика и сравнить цены с доставкой?",
    ),
    (
        "§ 2. Согласование",
        "До 50 000 ₽ включительно заказ согласует руководитель отдела. Свыше 50 000 ₽ требуется согласование директора.",
        "Кто утверждает закупку? Лимит, порог оплаты, согласование счёта.",
    ),
    (
        "§ 3. Срок",
        "Исключите предложения, которые поступят позже указанного срока. Если ни один поставщик не подходит, запросите новый срок.",
        "Что делать, если доставка опоздает?",
    ),
    (
        "§ 4. Документы",
        "К заявке приложите счёт и таблицу сравнения поставщиков. В заявке укажите количество, срок и стоимость с доставкой.",
        "Какие документы нужны для оформления заявки?",
    ),
]
OFFERS = [("Север", 460, 1800, 2), ("Вектор", 420, 4200, 5), ("Маяк", 485, 600, 1)]


def compare(quantity: int, days: int) -> dict:
    """Сравнить учебные предложения по сроку и полной сумме. Не размещает заказ."""
    if (
        type(quantity) is not int
        or not 1 <= quantity <= 10000
        or type(days) is not int
        or not 1 <= days <= 30
    ):
        raise ValueError("Количество 1–10000, срок 1–30 дней")
    with closing(sqlite3.connect(":memory:")) as db:
        db.row_factory = sqlite3.Row
        db.execute("CREATE TABLE offers (name TEXT, price INT, shipping INT, days INT)")
        db.executemany("INSERT INTO offers VALUES (?,?,?,?)", OFFERS)
        rows = [
            dict(x)
            for x in db.execute(
                """
            SELECT *, price * ? + shipping AS total, days <= ? AS eligible
            FROM offers ORDER BY eligible DESC, total, days
        """,
                (quantity, days),
            )
        ]
    best = rows[0] if rows[0]["eligible"] else None
    return {
        "rows": rows,
        "best": best,
        "approver": (
            ("директор" if best["total"] > 50000 else "руководитель отдела")
            if best
            else None
        ),
    }


if __name__ == "__main__":
    from mcp.server.fastmcp import FastMCP

    server = FastMCP("Учебные закупки")
    server.tool()(compare)
    server.run(transport="stdio")
