# Image Steganography

LSB steganography implementation for hiding text and files in images using Python.

## Features

- 📝 Hide text in images with capacity checking
- 📁 Hide any file type (PDF, images, documents, etc.)
- 🔍 Extract hidden data from steganographic images  
- 🎯 4 different pixel selection methods
- 📋 Metadata header with file information
- ✅ Comprehensive test coverage

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Hide text in image
python -c "
from steganography import Steganography
s = Steganography()
s.hide_text('photo.jpg', 'Secret message!', 'stego.png')
s.extract_data('stego.png', 'output/')
"
```

## Usage

```python
from steganography import Steganography

stego = Steganography()

# Hide text
stego.hide_text("image.jpg", "Secret text", "output.png")

# Hide file  
stego.hide_file("image.jpg", "document.pdf", "output.png")

# Extract data
stego.extract_data("stego_image.png", "extracted/")

# Check capacity
info = stego.analyze_image("image.jpg")
print(f"Capacity: {info['capacities'][0]['capacity_bytes']} bytes")
```

## Storage Methods

| Method | Description | Capacity |
|--------|-------------|----------|
| 0 | Every pixel | Highest |
| 1 | Every even pixel | Medium |
| 2 | Every odd pixel | Medium |  
| 3 | Pixels on the edges | Lowest |

## Testing

### Professional Tests (pytest)
```bash
# Run all tests
pytest test_steganography.py -v

# Quick test
pytest test_steganography.py -q
```

### Demo
```bash
# Run complete demonstration of all features
python test_demo.py
```

## Technical Details

**Header Structure (580 bits):**
- 1 bit: Data type (0=text, 1=file)
- 3 bits: Storage method (0-3)
- 512 bits: Filename (max 64 chars)
- 32 bits: Start position  
- 32 bits: End position

**LSB Steganography:** Modifies the least significant bit of each RGB channel to hide data while maintaining visual quality.

## Examples

Hide an image inside another image:
```python
stego = Steganography()
stego.hide_file('large_photo.jpg', 'secret_image.png', 'result.png')
stego.extract_data('result.png', 'extracted/')
```

Unicode text support:
```python
stego.hide_text('photo.jpg', 'Secret: 🔒 áéíóú', 'output.png')
```

## Requirements

- Python 3.7+
- Pillow (PIL)
- NumPy
- pytest (for testing)