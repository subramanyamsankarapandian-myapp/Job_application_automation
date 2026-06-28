import os
from PIL import Image

def generate_icons(png_source_path):
    print(f"Generating icon sizes from source: {png_source_path}")
    img = Image.open(png_source_path)
    
    # Define directories
    base_dir = "assets"
    icons_dir = os.path.join(base_dir, "icons")
    tray_dir = os.path.join(base_dir, "tray")
    notif_dir = os.path.join(base_dir, "notifications")
    fav_dir = os.path.join(base_dir, "favicons")
    
    os.makedirs(icons_dir, exist_ok=True)
    os.makedirs(tray_dir, exist_ok=True)
    os.makedirs(notif_dir, exist_ok=True)
    os.makedirs(fav_dir, exist_ok=True)
    
    # Save standard sizes
    img.resize((512, 512), Image.Resampling.LANCZOS).save(os.path.join(icons_dir, "icon.png"))
    img.resize((256, 256), Image.Resampling.LANCZOS).save(os.path.join(icons_dir, "icon-256.png"))
    img.resize((128, 128), Image.Resampling.LANCZOS).save(os.path.join(icons_dir, "icon-128.png"))
    img.resize((64, 64), Image.Resampling.LANCZOS).save(os.path.join(icons_dir, "icon-64.png"))
    img.resize((32, 32), Image.Resampling.LANCZOS).save(os.path.join(icons_dir, "icon-32.png"))
    img.resize((16, 16), Image.Resampling.LANCZOS).save(os.path.join(icons_dir, "icon-16.png"))
    
    # Save Tray, Notification, and Favicon
    img.resize((32, 32), Image.Resampling.LANCZOS).save(os.path.join(tray_dir, "tray.png"))
    img.resize((64, 64), Image.Resampling.LANCZOS).save(os.path.join(notif_dir, "notification.png"))
    img.resize((32, 32), Image.Resampling.LANCZOS).save(os.path.join(fav_dir, "favicon.png"))
    
    # Save Windows multi-size ICO
    ico_sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    ico_images = []
    for sz in ico_sizes:
        ico_images.append(img.resize(sz, Image.Resampling.LANCZOS))
        
    ico_path = os.path.join(icons_dir, "icon.ico")
    ico_images[0].save(ico_path, format="ICO", sizes=ico_sizes, append_images=ico_images[1:])
    print(f"ICO generated successfully at: {ico_path}")

if __name__ == "__main__":
    import glob
    art_dir = r"C:\Users\ssank\.gemini\antigravity-ide\brain\523d14cf-2e8d-43a2-96ad-e4a973b1bf9d"
    png_files = glob.glob(os.path.join(art_dir, "simplified_icon_*.png"))
    if png_files:
        generate_icons(png_files[0])
    else:
        print("Simplified PNG logo file not found in artifacts.")
