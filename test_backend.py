from metadata_utils import load_metadata, get_readable_metadata, update_metadata
from PIL import Image
import io
import piexif

def test_backend_logic():
    print("Creating sample image...")
    # Create a simple image
    img = Image.new('RGB', (100, 100), color = 'red')
    
    # Add initial metadata
    exif_dict = {"0th":{}, "Exif":{}, "GPS":{}, "1st":{}, "thumbnail":None}
    exif_dict["0th"][piexif.ImageIFD.Software] = "Original Software".encode('utf-8')
    exif_bytes = piexif.dump(exif_dict)
    
    img_bytes_io = io.BytesIO()
    img.save(img_bytes_io, "jpeg", exif=exif_bytes)
    original_bytes = img_bytes_io.getvalue()
    
    print("Testing Load...")
    loaded_exif, _ = load_metadata(original_bytes)
    readable = get_readable_metadata(loaded_exif)
    print("Readable Metadata:", readable)
    
    if "Image: Software" in readable and readable["Image: Software"] == "Original Software":
        print("PASS: Initial metadata loaded correctly.")
    else:
        print("FAIL: Initial metadata check failed.")

    print("\nTesting Update...")
    # Update Software
    updates = {"Image: Software": "New Updated Software"}
    new_bytes = update_metadata(original_bytes, updates)
    
    # Verify update
    print("Verifying Update...")
    new_exif, _ = load_metadata(new_bytes)
    new_readable = get_readable_metadata(new_exif)
    print("New Readable Metadata:", new_readable)
    
    if "Image: Software" in new_readable and new_readable["Image: Software"] == "New Updated Software":
        print("PASS: Metadata updated correctly.")
    else:
        print("FAIL: Metadata update check failed.")

if __name__ == "__main__":
    test_backend_logic()
