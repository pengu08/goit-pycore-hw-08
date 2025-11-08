from collections import UserDict
from datetime import datetime, date
import pickle

def input_error(func):
    def inner(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except ValueError as e:
            return str(e)
        except KeyError:
            return "Contact not found."
        except IndexError:
            return "Invalid command format."
        except Exception as e:
            return f"An error occurred: {str(e)}"
    return inner

class Field:
    def __init__(self, value):
        self.value = value

    def __str__(self):
        return str(self.value)

class Name(Field):
    def __init__(self, value):
        if value is None:
            raise ValueError("Name cannot be None")
        s = str(value).strip()
        if not s:
            raise ValueError("Name cannot be empty")
        self.value = s

class Phone(Field):
    def __init__(self, value):
        self.value = value  

    @property
    def value(self):
        return self._value

    @value.setter
    def value(self, value):
        if value is None:
            raise ValueError("Phone cannot be None")

        # приймаємо числа або рядки
        s = str(value).strip()
        if not s:
            raise ValueError("Phone cannot be empty")
        cleaned = s.replace(' ', '').replace('-', '').replace('(', '').replace(')', '')

        if cleaned.startswith('+'):
            digits = cleaned[1:]
            if not digits.isdigit():
                raise ValueError("Invalid phone format; only digits allowed after '+'")
            if not (7 <= len(digits) <= 15):
                raise ValueError("Phone number digits count must be between 7 and 15")
            self._value = '+' + digits
            return

        if not cleaned.isdigit():
            raise ValueError("Invalid phone format; only digits allowed")
        if not (7 <= len(cleaned) <= 15):
            raise ValueError("Phone number digits count must be between 7 and 15")
        self._value = cleaned

class Record:
    def __init__(self, name):
        self.name = Name(name)
        self.phones = []
        self.birthday = None

    def add_phone(self, phone):
        self.phones.append(Phone(phone))

    def remove_phone(self, phone):
        self.phones = [p for p in self.phones if p.value != phone]

    def edit_phone(self, phone, value):
        for p in self.phones:
            if p.value == phone:
                p.value = value  # використовуємо setter для валідації
                return

    def find_phone(self, phone):
        for p in self.phones:
            if p.value == phone:
                return p
        return None
    
    def add_birthday(self, birthday):
        self.birthday = Birthday(birthday)

    def __str__(self):
        return f"Contact name: {self.name.value}, phones: {'; '.join(p.value for p in self.phones)}"

class AddressBook(UserDict):
    # реалізація класу
    def add_record(self, record):
        self.data[record.name.value] = record

    def find(self, name):
        return self.data.get(name, None)

    def delete(self, name):
        if name in self.data:
            del self.data[name]
    
    def save_to_file(self, filename="addressbook.pkl"):
        """Зберігає адресну книгу у файл за допомогою pickle"""
        with open(filename, "wb") as f:
            pickle.dump(self.data, f)
    
    @classmethod
    def load_from_file(cls, filename="addressbook.pkl"):
        """Завантажує адресну книгу з файлу за допомогою pickle"""
        try:
            with open(filename, "rb") as f:
                data = pickle.load(f)
                book = cls()
                book.data = data
                return book
        except FileNotFoundError:
            return cls()  # Повертаємо нову порожню книгу, якщо файл не знайдено

    def get_upcoming_birthdays(self, days=7):
        today = date.today()
        upcoming = []
        for record in self.data.values():
            if record.birthday is not None:
                bday = record.birthday.value
                try:
                    next_birthday = bday.replace(year=today.year)
                except ValueError:
                    next_birthday = date(today.year, 2, 28)
                
                if next_birthday < today:
                    try:
                        next_birthday = bday.replace(year=today.year + 1)
                    except ValueError:
                        # Leap year issue for next year
                        next_birthday = date(today.year + 1, 2, 28)
                
                delta = (next_birthday - today).days
                if 0 <= delta <= days:
                    upcoming.append(record)
        return upcoming

class Birthday(Field):
    def __init__(self, value):
        self.value = value  

    @property
    def value(self):
        return self._value

    @value.setter
    def value(self, value):
        if value is None:
            raise ValueError("Birthday value cannot be None")

        if isinstance(value, datetime):
            self._value = value.date()
            return

        if isinstance(value, date):
            self._value = value
            return

        if isinstance(value, str):
            s = value.strip()
            if not s:
                raise ValueError("Empty date string. Use DD.MM.YYYY")
            try:
                self._value = datetime.strptime(s, "%d.%m.%Y").date()
            except ValueError:
                raise ValueError("Invalid date format. Use DD.MM.YYYY")
            return

        raise TypeError("Birthday must be a date, datetime, or string in DD.MM.YYYY format")

@input_error
def add_birthday(args, book):
    if len(args) != 2:
        raise IndexError("Give me name and birthday please.")
    
    name, birthday = args
    record = book.find(name)
    if record is None:
        raise KeyError(f"Contact {name} not found.")
    
    record.add_birthday(birthday)
    return f"Birthday added for {name}."

@input_error
def show_birthday(args, book):
    if len(args) != 1:
        raise IndexError("Give me name please.")
    
    name = args[0]
    record = book.find(name)
    if record is None:
        raise KeyError(f"Contact {name} not found.")
    
    if record.birthday is None:
        return f"{name} has no birthday set."
    
    return f"{name}'s birthday: {record.birthday.value.strftime('%d.%m.%Y')}"

@input_error
def birthdays(args, book):
    days = 7  # за замовчуванням 7 днів
    if args and len(args) > 0:
        try:
            days = int(args[0])
        except ValueError:
            raise ValueError("Days must be a number.")
    
    upcoming = book.get_upcoming_birthdays(days)
    if not upcoming:
        return f"No upcoming birthdays in the next {days} days."
    
    result = f"Upcoming birthdays in the next {days} days:\n"
    for record in upcoming:
        result += f"{record.name.value}: {record.birthday.value.strftime('%d.%m.%Y')}\n"
    
    return result.strip()

@input_error
def add_contact(args, book):
    if len(args) != 2:
        raise IndexError("Give me name and phone please.")
    
    name, phone = args
    record = book.find(name)
    
    if record is None:
        record = Record(name)
        record.add_phone(phone)
        book.add_record(record)
        return f"Contact {name} added."
    else:
        record.add_phone(phone)
        return f"Phone {phone} added to contact {name}."

@input_error
def change_contact(args, book):
    if len(args) != 3:
        raise IndexError("Give me name, old phone and new phone please.")
    
    name, old_phone, new_phone = args
    record = book.find(name)
    
    if record is None:
        raise KeyError(f"Contact {name} not found.")
    
    record.edit_phone(old_phone, new_phone)
    return f"Phone changed for {name}."

@input_error
def show_phone(args, book):
    if len(args) != 1:
        raise IndexError("Give me name please.")
    
    name = args[0]
    record = book.find(name)
    
    if record is None:
        raise KeyError(f"Contact {name} not found.")
    
    if not record.phones:
        return f"{name} has no phones."
    
    phones = "; ".join(phone.value for phone in record.phones)
    return f"{name}: {phones}"

@input_error
def show_all(args, book):
    if not book.data:
        return "No contacts found."
    
    result = "All contacts:\n"
    for record in book.data.values():
        result += str(record) + "\n"
    
    return result.strip()

def parse_input(user_input):
    cmd, *args = user_input.split()
    cmd = cmd.strip().lower()
    return cmd, args

def main():
    book = AddressBook.load_from_file()
    print("Welcome to the assistant bot!")
    
    while True:
        user_input = input("Enter a command: ")
        command, args = parse_input(user_input)
        
        if command in ["close", "exit"]:
            book.save_to_file()
            print("Good bye!")
            break
        elif command == "hello":
            print("Hello!")
        elif command == "add":
            print(add_contact(args, book))
        elif command == "change":
            print(change_contact(args, book))
        elif command == "phone":
            print(show_phone(args, book))
        elif command == "all":
            print(show_all(args, book))
        elif command == "add-birthday":
            print(add_birthday(args, book))
        elif command == "show-birthday":
            print(show_birthday(args, book))
        elif command == "birthdays":
            print(birthdays(args, book))
        else:
            print("Invalid command.")

if __name__ == "__main__":
    main()