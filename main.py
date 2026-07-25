from fibonacci import generate_fibonacci
from todo import run_menu
from babynames import extract_names, create_baby_names_table, save_names

# Path to your baby names HTML file — you placed it in the project root.
HTML_PATH = "baby2008.html"


def handle_fibonacci():
    raw_n = input("How many terms? ").strip()
    try:
        n = int(raw_n)
        print(generate_fibonacci(n))
    except (ValueError, TypeError) as e:
        print(f"Invalid input: {e}")


def handle_baby_names():
    try:
        create_baby_names_table()
        names = extract_names(HTML_PATH)
        save_names(names)
    except FileNotFoundError as e:
        print(e)
    except ConnectionError as e:
        print(f"Database error: {e}")


def main():
    while True:
        try:
            print("\n1) Fibonacci  2) To-Do List  3) Baby Names  4) Exit")
            choice = input("Choose an option: ").strip()

            if choice == "1":
                handle_fibonacci()
            elif choice == "2":
                run_menu()
            elif choice == "3":
                handle_baby_names()
            elif choice == "4":
                break
            else:
                print("Invalid choice.")

        except (KeyboardInterrupt, EOFError):
            print("\nExiting.")
            break


if __name__ == "__main__":
    main()