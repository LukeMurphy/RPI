import tkinter as tk

root = tk.Tk()
root.attributes("-fullscreen", False)

current_animation = "idle"

def set_animation(name):
    global current_animation
    current_animation = name.char
    print(f"Switched to: {current_animation}")
    # Trigger your canvas redraw / animation state change here


root.bind("<KeyRelease>", lambda e : set_animation(e))

# Keep focus locked on the window so key events aren't missed
root.focus_force()
root.mainloop()