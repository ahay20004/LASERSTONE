import tkinter as tk

from city.university_plaza import open_university_plaza
from city.research_labs import review_saved_scaps


def not_ready():
    print("Building under construction...")


def main():
    root = tk.Tk()
    root.withdraw()
    callbacks = {
        "college_of_materials": not_ready,
        "college_of_physics": not_ready,
        "college_of_engineering": not_ready,
        "college_of_intelligence": not_ready,
        "house_of_scientific_expertise": not_ready,
        "grand_scientific_library": not_ready,
        "research_laboratories": lambda: review_saved_scaps(root),
    }
    open_university_plaza(root, [], callbacks)
    root.mainloop()


if __name__ == "__main__":
    main()
