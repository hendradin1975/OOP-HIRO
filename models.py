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
    
    @property
    def added_on(self):
        return self._added_on

    def set_shelf_days(self, days):
        if days < 1:
            raise ValueError("Masa simpan minimal 1 hari")
        self._shelf_days = days
        
    def set_expiry(self, new_date):
        days = (new_date - self._added_on).days
        if days < 0:
            raise ValueError("Expiry date cannot be before the date added")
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
    """Produk susu: memakai tanggal kedaluwarsa yang tertera di kemasan
    (diisi pengguna), bukan dihitung dari masa simpan."""

    CATEGORY = "Dairy"

    def __init__(self, name, printed_expiry, added_on=None):
        super().__init__(name, added_on)
        self._printed_expiry = printed_expiry

    def expires_on(self):
        return self._printed_expiry
    
    def set_expiry(self, new_date):
        if new_date < self._added_on:
            raise ValueError("Expiry date cannot be before the date added")
        self._printed_expiry = new_date

    def to_dict(self):
        data = super().to_dict()
        data["printed_expiry"] = self._printed_expiry.isoformat()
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
        return Dairy(
            data["name"],
            printed_expiry=date.fromisoformat(data["printed_expiry"]),
            added_on=added_on,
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