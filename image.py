from tkinter import *
from tkinter import filedialog
from PIL import Image, ImageTk
from stegano import lsb
import base64, os, threading, torch
from diffusers import StableDiffusionPipeline

# ---------------- AI MODEL SETUP ---------------- #
modelid = "CompVis/stable-diffusion-v1-4"

if torch.cuda.is_available():
    device = "cuda"
    dtype = torch.float16
    hardware_status = f"GPU: {torch.cuda.get_device_name(0)}"
else:
    device = "cpu"
    dtype = torch.float32
    hardware_status = "CPU Mode"

pipe = StableDiffusionPipeline.from_pretrained(modelid, torch_dtype=dtype)
pipe.enable_attention_slicing()
if device == "cpu":
    pipe.vae.enable_slicing()
pipe.safety_checker = None
pipe.to(device)

# ---------------- CONFIG ---------------- #
root = Tk()
root.title(f"AI Image Steganography [{hardware_status}]")
root.geometry("950x620+120+80")
root.resizable(False, False)
root.configure(bg="#2f4155")

filename = None
secret = None
generated_image_path = "generated_ai_image.png"

# ---------------- UI HELPERS ---------------- #
def custom_msg(title, message, color="#3498db"):
    msg = Toplevel(root)
    msg.title(title)
    msg.geometry("380x200+450+300")
    msg.configure(bg="#1c2a38")
    Label(msg, text=title.upper(), bg="#1c2a38", fg=color, font="arial 13 bold").pack(pady=15)
    Label(msg, text=message, bg="#1c2a38", fg="white", font="arial 10", wraplength=320).pack(pady=5)
    Button(msg, text="OK", width=12, bg=color, fg="white", font="arial 10 bold", bd=0,
           command=msg.destroy).pack(pady=20)

def custom_ask(title, prompt, is_pwd=False):
    result = {"value": None}
    ask = Toplevel(root)
    ask.title(title)
    ask.geometry("400x240+440+280")
    ask.configure(bg="#1c2a38")

    Label(ask, text=title.upper(), bg="#1c2a38", fg="#3498db", font="arial 13 bold").pack(pady=15)
    Label(ask, text=prompt, bg="#1c2a38", fg="white").pack()

    entry = Entry(ask, font="arial 12", width=30, bd=0, show="*" if is_pwd else "")
    entry.pack(pady=20, ipady=8)
    entry.focus()

    def submit():
        result["value"] = entry.get()
        ask.destroy()

    Button(ask, text="CONFIRM", width=15, bg="#2ecc71", fg="white",
           font="arial 10 bold", command=submit).pack(pady=10)

    root.wait_window(ask)
    return result["value"]

# ---------------- IMAGE DISPLAY ---------------- #
def display_image(path):
    if path and os.path.exists(path):
        img = Image.open(path).resize((280, 280))
        img = ImageTk.PhotoImage(img)
        lbl.configure(image=img)
        lbl.image = img

def open_image():
    global filename
    path = filedialog.askopenfilename()
    if path:
        filename = path
        display_image(path)

def clear_image():
    global filename
    lbl.config(image="")
    lbl.image = None
    filename = None

# ---------------- AI GENERATION (THREADED) ---------------- #
def generate_ai_image():
    prompt = custom_ask("AI Designer", "Describe the image you want:")
    if not prompt: return
    custom_msg("Processing", "Generating image... Please wait.")

    threading.Thread(target=run_ai, args=(prompt,)).start()

def run_ai(prompt):
    global filename
    try:
        res = 512 if device == "cuda" else 384
        image = pipe(prompt, num_inference_steps=20, guidance_scale=7.5,
                     height=res, width=res).images[0]
        image.save(generated_image_path)
        filename = generated_image_path
        root.after(0, lambda: display_image(filename))
        root.after(0, lambda: custom_msg("Success", "AI Image generated!", "#2ecc71"))
    except Exception as e:
        root.after(0, lambda: custom_msg("Error", str(e), "#e74c3c"))

# ---------------- STEGANOGRAPHY ---------------- #
def Hide():
    global secret
    if not filename:
        custom_msg("Error", "Load an image first", "#e74c3c")
        return

    message = text1.get("1.0", END).strip()
    if not message:
        custom_msg("Error", "Enter message", "#e74c3c")
        return

    if len(message) > 5000:
        custom_msg("Error", "Message too large!", "#e74c3c")
        return

    password = custom_ask("Security", "Create password:", True)
    if not password: return

    encoded = base64.b64encode(f"{password}|{message}".encode()).decode()
    secret = lsb.hide(filename, encoded)
    custom_msg("Success", "Message hidden!", "#2ecc71")

def Show():
    if not filename:
        custom_msg("Error", "Load image first", "#e74c3c")
        return

    password = custom_ask("Security", "Enter password:", True)
    try:
        hidden = lsb.reveal(filename)
        if not hidden: raise ValueError

        decoded = base64.b64decode(hidden).decode()
        saved_pass, message = decoded.split("|", 1)

        if password == saved_pass:
            text1.delete("1.0", END)
            text1.insert(END, message)
            update_count()
            custom_msg("Success", "Message revealed!", "#2ecc71")
        else:
            custom_msg("Access Denied", "Wrong password!", "#e74c3c")
    except:
        custom_msg("Error", "No hidden data found!", "#e74c3c")

def save():
    global secret
    if not secret:
        custom_msg("Error", "Nothing to save!", "#e74c3c")
        return

    path = filedialog.asksaveasfilename(defaultextension=".png",
                                       filetypes=[("PNG file","*.png")])
    if path:
        secret.save(path)
        custom_msg("Saved", "Encrypted image saved!", "#2ecc71")
        text1.delete("1.0", END)
        update_count()

# ---------------- CHARACTER COUNTER ---------------- #
def update_count(event=None):
    count = len(text1.get("1.0", END)) - 1
    count_label.config(text=f"Characters: {count}")

# ---------------- UI ---------------- #
Label(root, text="AI IMAGE STEGANOGRAPHY", bg="#2f4155", fg="white",
      font="arial 24 bold").pack(pady=10)

f_left = Frame(root, bd=3, bg="black", width=420, height=340)
f_left.place(x=20, y=100)
lbl = Label(f_left, bg="black")
lbl.place(relx=0.5, rely=0.5, anchor=CENTER)

frame_op_left = Frame(root, bd=3, bg="#2f4155", width=420, height=150)
frame_op_left.place(x=20, y=460)

Button(frame_op_left, text="Open Image", width=16, font="arial 12 bold",
       command=open_image).place(x=25, y=15)
Button(frame_op_left, text="AI Generator", width=16, font="arial 12 bold",
       bg="#3498db", fg="white", command=generate_ai_image).place(x=230, y=15)
Button(frame_op_left, text="Clear Image", width=36, font="arial 12 bold",
       command=clear_image).place(x=27, y=80)

# -------- RIGHT PANEL WITH SCROLL + COUNTER -------- #
f_right = Frame(root, bd=3, bg="white", width=420, height=340, relief=GROOVE)
f_right.place(x=480, y=100)
f_right.pack_propagate(False)

text_container = Frame(f_right, bg="white")
text_container.pack(side=TOP, fill=BOTH, expand=True)

scrollbar1 = Scrollbar(text_container)
scrollbar1.pack(side=RIGHT, fill=Y)

text1 = Text(text_container, font="arial 14", bg="white", fg="black",
             wrap=WORD, bd=0, yscrollcommand=scrollbar1.set)
text1.pack(side=LEFT, fill=BOTH, expand=True)
scrollbar1.config(command=text1.yview)

text1.bind("<KeyRelease>", update_count)

count_label = Label(f_right, text="Characters: 0", bg="#eeeeee",
                    fg="black", font="arial 10")
count_label.pack(side=BOTTOM, fill=X)

# -------- RIGHT BUTTONS -------- #
frame_op_right = Frame(root, bd=3, bg="#2f4155", width=420, height=150)
frame_op_right.place(x=480, y=460)

Button(frame_op_right, text="Hide Data", width=16, font="arial 12 bold", command=Hide).place(x=25, y=15)
Button(frame_op_right, text="Show Data", width=16, font="arial 12 bold", command=Show).place(x=230, y=15)
Button(frame_op_right, text="Save Image", width=36, font="arial 12 bold",
       bg="#2ecc71", fg="white", command=save).place(x=27, y=80)

root.mainloop()
