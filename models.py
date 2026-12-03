"""models.py - logika OOP Eat-Me-First (tanpa kode tampilan)."""

from abc import ABC, abstractmethod
from datetime import date, timedelta


class FoodItem(ABC):
    """Abstraction: kelas dasar makanan. expires_on() wajib dibuat subclass."""

    CATEGORY = "Food"
    DEFAULT_SHELF_DAYS = 5

    def __init__(self, name, added_on=None, shelf_days=None):
        self._name = name
        self._added_on = added_on or date.today()
        self._shelf_days = (
            shelf_days if shelf_days is not None else self.DEFAULT_SHELF_DAYS
        )

    # --- Encapsulation: atribut private, diakses lewat property ---
    @property
    def name(self):
        return self._name

    @property
    def category(self):
        return self.CATEGORY

    @property
    def shelf_days(self):
        return self._shelf_days

    def set_shelf_days(self, days):
        if days < 1:
            raise ValueError("Masa simpan minimal 1 hari")
        self._shelf_days = days

    def _default_expiry(self):
        return self._added_on + timedelta(days=self._shelf_days)

    # --- Polymorphism: tiap subclass punya aturan sendiri ---
    @abstractmethod
    def expires_on(self): ...

    def days_left(self):
        return (self.expires_on() - date.today()).days

    # --- Pengganti Comparable: dipakai oleh sorted() ---
    def __lt__(self, other):
        return self.expires_on() < other.expires_on()

    # --- Simpan / baca (untuk storage.py) ---
    def to_dict(self):
        return {
            "category": self.CATEGORY,
            "name": self._name,
            "added_on": self._added_on.isoformat(),
            "shelf_days": self._shelf_days,
        }


class Vegetable(FoodItem):
    CATEGORY = "Vegetable"
    DEFAULT_SHELF_DAYS = 5

    def expires_on(self):
        return self._default_expiry()


class Fruit(FoodItem):
    CATEGORY = "Fruit"
    DEFAULT_SHELF_DAYS = 7

    def expires_on(self):
        return self._default_expiry()


class Spice(FoodItem):
    CATEGORY = "Spice"
    DEFAULT_SHELF_DAYS = 180

    def expires_on(self):
        return self._default_expiry()


class Meat(FoodItem):
    """Termasuk seafood."""

    CATEGORY = "Meat"
    DEFAULT_SHELF_DAYS = 2

    def expires_on(self):
        return self._default_expiry()


class Other(FoodItem):
    """Fallback: masa simpan wajib diisi user."""

    CATEGORY = "Other"

    def expires_on(self):
        return self._default_expiry()


class Dairy(FoodItem):
    """Punya tanggal kedaluwarsa kemasan. Setelah open(), masa simpannya
    jadi (tanggal dibuka + shelf_days), mana yang lebih dulu."""

    CATEGORY = "Dairy"
    DEFAULT_SHELF_DAYS = 5  # hari setelah dibuka

    def __init__(
        self, name, printed_expiry, added_on=None, shelf_days=None, opened_on=None
    ):
        super().__init__(name, added_on, shelf_days)
        self._printed_expiry = printed_expiry
        self._opened_on = opened_on  # private: hanya berubah lewat open()

    @property
    def is_opened(self):
        return self._opened_on is not None

    def open(self):
        if self._opened_on is None:
            self._opened_on = date.today()

    def expires_on(self):
        if self._opened_on is None:
            return self._printed_expiry
        after_open = self._opened_on + timedelta(days=self._shelf_days)
        return min(self._printed_expiry, after_open)

    def to_dict(self):
        data = super().to_dict()
        data["printed_expiry"] = self._printed_expiry.isoformat()
        data["opened_on"] = self._opened_on.isoformat() if self._opened_on else None
        return data


# Daftar kategori untuk dropdown dan untuk membaca data tersimpan
CATEGORIES = {
    "Vegetable": Vegetable,
    "Fruit": Fruit,
    "Spice": Spice,
    "Dairy": Dairy,
    "Meat": Meat,
    "Other": Other,
}


def food_from_dict(data):
    """Membuat objek yang tepat dari dict hasil to_dict()."""
    cls = CATEGORIES[data["category"]]
    added_on = date.fromisoformat(data["added_on"])
    if cls is Dairy:
        opened = data.get("opened_on")
        return Dairy(
            data["name"],
            printed_expiry=date.fromisoformat(data["printed_expiry"]),
            added_on=added_on,
            shelf_days=data["shelf_days"],
            opened_on=date.fromisoformat(opened) if opened else None,
        )
    return cls(data["name"], added_on=added_on, shelf_days=data["shelf_days"])


class Fridge:
    """Composition: Fridge punya banyak FoodItem."""

    def __init__(self, items=None):
        self._items = list(items or [])

    def add(self, item):
        self._items.append(item)

    def remove(self, item):
        self._items.remove(item)

    def eat_first(self):
        """Urut dari yang paling dekat basi. Memanggil __lt__ tiap item."""
        return sorted(self._items)

    def all_items(self):
        return list(self._items)
