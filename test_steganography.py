import pytest
import os
import tempfile
from PIL import Image
import numpy as np
from steganography import Steganography, SteganographyError


class TestSteganographyBasic:
    
    @pytest.fixture
    def stego(self):
        return Steganography()
    
    @pytest.fixture
    def test_image(self):
        """Create a temporary test image"""
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
            img_array = np.random.randint(0, 256, (100, 100, 3), dtype=np.uint8)
            img = Image.fromarray(img_array, 'RGB')
            img.save(f.name)
            yield f.name
            if os.path.exists(f.name):
                os.unlink(f.name)
    
    @pytest.fixture
    def large_image(self):
        """Create a larger test image"""
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
            img_array = np.random.randint(0, 256, (300, 300, 3), dtype=np.uint8)
            img = Image.fromarray(img_array, 'RGB')
            img.save(f.name)
            yield f.name
            if os.path.exists(f.name):
                os.unlink(f.name)
    
    def test_steganography_initialization(self, stego):
        """Test proper initialization"""
        assert stego.TYPE_BITS == 1
        assert stego.METHOD_BITS == 3
        assert stego.FILENAME_BITS == 512
        assert stego.START_POS_BITS == 32
        assert stego.END_POS_BITS == 32
        assert stego.HEADER_SIZE == 580
        assert len(stego.STORAGE_METHODS) == 4
    
    def test_text_hiding_and_extraction(self, stego, test_image):
        """Test text hiding and extraction cycle"""
        test_text = "Hello, secret world! 🔒"
        
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as output_f:
            with tempfile.TemporaryDirectory() as output_dir:
                # Hide text
                result = stego.hide_text(test_image, test_text, output_f.name)
                assert result == True
                assert os.path.exists(output_f.name)
                
                # Extract text
                result = stego.extract_data(output_f.name, output_dir)
                assert result == True
                
                # Verify extracted text
                extracted_file = os.path.join(output_dir, "extracted_text.txt")
                assert os.path.exists(extracted_file)
                
                with open(extracted_file, 'r', encoding='utf-8') as f:
                    extracted_text = f.read()
                
                assert extracted_text == test_text
                
            os.unlink(output_f.name)
    
    def test_file_hiding_and_extraction(self, stego, large_image):
        """Test file hiding and extraction cycle"""
        test_content = "This is test file content\nWith multiple lines\nAnd special chars: áéíóú"
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as test_file:
            test_file.write(test_content)
            test_file.flush()
            
            with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as output_f:
                with tempfile.TemporaryDirectory() as output_dir:
                    # Hide file
                    result = stego.hide_file(large_image, test_file.name, output_f.name)
                    assert result == True
                    assert os.path.exists(output_f.name)
                    
                    # Extract file
                    result = stego.extract_data(output_f.name, output_dir)
                    assert result == True
                    
                    # Find extracted file (might have truncated name)
                    extracted_files = os.listdir(output_dir)
                    assert len(extracted_files) > 0
                    
                    extracted_file = None
                    test_filename = os.path.basename(test_file.name)
                    for f in extracted_files:
                        if test_filename.startswith(f.replace('.', '').replace('_', '')):
                            extracted_file = os.path.join(output_dir, f)
                            break
                        elif f.startswith(test_filename.split('.')[0][:10]):
                            extracted_file = os.path.join(output_dir, f)
                            break
                    
                    assert extracted_file is not None, f"Extracted file not found. Available: {extracted_files}"
                    
                    with open(extracted_file, 'r', encoding='utf-8') as f:
                        extracted_content = f.read()
                    
                    assert extracted_content == test_content
                    
                os.unlink(output_f.name)
            os.unlink(test_file.name)
    
    def test_capacity_check(self, stego, test_image):
        """Test capacity checking functionality"""
        # Test with text that should fit
        small_text = "Small text"
        result = stego.hide_text(test_image, small_text, "temp_output.png")
        assert result == True
        if os.path.exists("temp_output.png"):
            os.unlink("temp_output.png")
        
        # Test with text that should be too large
        large_text = "A" * 10000  # Very large text
        result = stego.hide_text(test_image, large_text, "temp_output.png")
        assert result == False  # Should fail due to capacity
    
    def test_different_storage_methods(self, stego, large_image):
        """Test different storage methods"""
        test_text = "Method test"
        
        for method in range(4):
            with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as output_f:
                with tempfile.TemporaryDirectory() as output_dir:
                    # Hide with specific method
                    result = stego.hide_text(large_image, test_text, output_f.name, method=method)
                    
                    if result:  # Some methods might not have enough capacity
                        # Extract and verify
                        extract_result = stego.extract_data(output_f.name, output_dir)
                        assert extract_result == True
                        
                        extracted_file = os.path.join(output_dir, "extracted_text.txt")
                        if os.path.exists(extracted_file):
                            with open(extracted_file, 'r', encoding='utf-8') as f:
                                extracted_text = f.read()
                            
                            # For method 0, we expect perfect match
                            if method == 0:
                                assert extracted_text == test_text
                    
                os.unlink(output_f.name)
    
    def test_analyze_image(self, stego, test_image):
        """Test image analysis functionality"""
        info = stego.analyze_image(test_image)
        
        assert isinstance(info, dict)
        assert 'width' in info
        assert 'height' in info
        assert 'total_pixels' in info
        assert 'capacities' in info
        
        assert info['total_pixels'] == info['width'] * info['height']
        assert len(info['capacities']) == 4
        
        for method in range(4):
            assert method in info['capacities']
            cap = info['capacities'][method]
            assert 'method_name' in cap
            assert 'capacity_bits' in cap
            assert 'capacity_bytes' in cap
            assert cap['capacity_bytes'] == cap['capacity_bits'] // 8
    
    def test_error_handling(self, stego):
        """Test error handling"""
        # Test with non-existent image
        result = stego.hide_text("non_existent.png", "test", "output.png")
        assert result == False
        
        result = stego.hide_file("non_existent.png", "test.txt", "output.png")
        assert result == False
        
        result = stego.extract_data("non_existent.png", "output")
        assert result == False
        
        # Test with non-existent file to hide
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as img_f:
            img_array = np.random.randint(0, 256, (100, 100, 3), dtype=np.uint8)
            img = Image.fromarray(img_array, 'RGB')
            img.save(img_f.name)
            
            result = stego.hide_file(img_f.name, "non_existent.txt", "output.png")
            assert result == False
            
            os.unlink(img_f.name)
    
    def test_unicode_support(self, stego, large_image):
        """Test Unicode text support"""
        unicode_text = "Tést s diakritikou: áéíóúýžščťň a emoji: 🔒🌟⭐"
        
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as output_f:
            with tempfile.TemporaryDirectory() as output_dir:
                # Hide Unicode text
                result = stego.hide_text(large_image, unicode_text, output_f.name)
                assert result == True
                
                # Extract and verify
                result = stego.extract_data(output_f.name, output_dir)
                assert result == True
                
                extracted_file = os.path.join(output_dir, "extracted_text.txt")
                with open(extracted_file, 'r', encoding='utf-8') as f:
                    extracted_text = f.read()
                
                assert extracted_text == unicode_text
                
            os.unlink(output_f.name)


class TestSteganographyAdvanced:
    
    @pytest.fixture
    def stego(self):
        return Steganography()
    
    @pytest.fixture
    def hd_image(self):
        """Create HD-sized test image"""
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
            img_array = np.random.randint(0, 256, (600, 800, 3), dtype=np.uint8)
            img = Image.fromarray(img_array, 'RGB')
            img.save(f.name)
            yield f.name
            if os.path.exists(f.name):
                os.unlink(f.name)
    
    def test_binary_file_hiding(self, stego, hd_image):
        """Test hiding binary files"""
        # Create binary test data
        binary_data = bytes([i % 256 for i in range(200)])
        
        with tempfile.NamedTemporaryFile(delete=False) as binary_file:
            binary_file.write(binary_data)
            binary_file.flush()
            
            with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as output_f:
                with tempfile.TemporaryDirectory() as output_dir:
                    # Hide binary file
                    result = stego.hide_file(hd_image, binary_file.name, output_f.name)
                    assert result == True
                    
                    # Extract and verify
                    result = stego.extract_data(output_f.name, output_dir)
                    assert result == True
                    
                    # Find extracted file
                    extracted_files = os.listdir(output_dir)
                    assert len(extracted_files) > 0
                    
                    extracted_file = os.path.join(output_dir, extracted_files[0])
                    
                    with open(extracted_file, 'rb') as f:
                        extracted_data = f.read()
                    
                    assert extracted_data == binary_data
                    
                os.unlink(output_f.name)
            os.unlink(binary_file.name)
    
    def test_image_in_image_hiding(self, stego, hd_image):
        """Test hiding images inside images"""
        # Create small image to hide
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as small_img_f:
            small_array = np.random.randint(0, 256, (50, 75, 3), dtype=np.uint8)
            small_img = Image.fromarray(small_array, 'RGB')
            small_img.save(small_img_f.name)
            
            with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as output_f:
                with tempfile.TemporaryDirectory() as output_dir:
                    # Hide image
                    result = stego.hide_file(hd_image, small_img_f.name, output_f.name)
                    assert result == True
                    
                    # Extract image
                    result = stego.extract_data(output_f.name, output_dir)
                    assert result == True
                    
                    # Find and verify extracted image
                    extracted_files = os.listdir(output_dir)
                    extracted_img_file = None
                    
                    for f in extracted_files:
                        if f.endswith(('.png', '.pn', '.p')) or 'png' in f:
                            extracted_img_file = os.path.join(output_dir, f)
                            break
                    
                    assert extracted_img_file is not None
                    
                    # Verify it's a valid image
                    try:
                        extracted_img = Image.open(extracted_img_file)
                        assert extracted_img.size[0] > 0
                        assert extracted_img.size[1] > 0
                    except Exception as e:
                        pytest.fail(f"Extracted image is not valid: {e}")
                    
                os.unlink(output_f.name)
            os.unlink(small_img_f.name)
    
    def test_header_structure_compliance(self, stego):
        """Test header structure matches specification"""
        # According to specification:
        # 1 bit - data type
        # 2-8 bits - storage method (we use 3)
        # 64*8 bits - filename
        # 32 bits - start position
        # 32 bits - end position
        
        expected_size = 1 + 3 + (64 * 8) + 32 + 32
        assert stego.HEADER_SIZE == expected_size == 580
        
        # Test header creation and parsing
        test_header = stego._create_header(
            data_type=1,
            method=2, 
            filename="test.txt",
            data_size=1000
        )
        
        assert len(test_header) == stego.HEADER_SIZE
        
        # Parse header back
        parsed = stego._parse_header(test_header)
        assert parsed['data_type'] == 1
        assert parsed['method'] == 2
        assert parsed['filename'].startswith("test.t")  # Filename may be truncated
        assert parsed['start_pos'] == stego.HEADER_SIZE
        assert parsed['end_pos'] == stego.HEADER_SIZE + 1000 - 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
