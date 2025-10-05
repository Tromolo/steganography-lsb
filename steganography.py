import os
from PIL import Image
from typing import Optional


class SteganographyError(Exception):
    pass


class Steganography:    
    def __init__(self):
        self.TYPE_BITS = 1       # (0=text, 1=file)
        self.METHOD_BITS = 3     # method(0-3)
        self.FILENAME_BITS = 512 # file name (64 chars)
        self.START_POS_BITS = 32 # start pos
        self.END_POS_BITS = 32   # end pos
        
        self.HEADER_SIZE = (self.TYPE_BITS + self.METHOD_BITS + 
                           self.FILENAME_BITS + self.START_POS_BITS + 
                           self.END_POS_BITS)
        
        self.STORAGE_METHODS = {
            0: "every pixel",
            1: "every even pixel", 
            2: "every odd pixel",
            3: "pixels on the edges"
        }
    
    def _get_pixel_positions(self, width: int, height: int, method: int) -> list:
        positions = []
        
        if method == 0:
            for y in range(height):
                for x in range(width):
                    positions.append((x, y))
                    
        elif method == 1:
            for y in range(height):
                for x in range(width):
                    if (x + y) % 2 == 0:
                        positions.append((x, y))
                        
        elif method == 2:
            for y in range(height):
                for x in range(width):
                    if (x + y) % 2 == 1:
                        positions.append((x, y))
                        
        elif method == 3:
            for x in range(width):
                positions.append((x, 0))
                if height > 1:
                    positions.append((x, height - 1))
            for y in range(1, height - 1):
                positions.append((0, y))
                if width > 1:
                    positions.append((width - 1, y))
        
        return positions
    
    def _calculate_capacity(self, width: int, height: int, method: int) -> int:
        positions = self._get_pixel_positions(width, height, method)
        total_capacity = len(positions) * 3  # 3 RGB channels
        available_capacity = total_capacity - self.HEADER_SIZE
        return max(0, available_capacity)
    
    def _int_to_bits(self, value: int, bit_count: int) -> str:
        return format(value, f'0{bit_count}b')
    
    def _bits_to_int(self, bits: str) -> int:
        if not bits:
            return 0
        return int(bits, 2)
    
    def _string_to_bits(self, text: str, bit_count: int) -> str:
        if not text:
            return '0' * bit_count
        
        text_bytes = text.encode('utf-8')
        bits = ''.join(format(byte, '08b') for byte in text_bytes)
        
        if len(bits) < bit_count:
            bits = bits.ljust(bit_count, '0')
        else:
            bits = bits[:bit_count]
            
        return bits
    
    def _bits_to_string(self, bits: str) -> str:
        if not bits:
            return ""
        
        bits = bits.rstrip('0')
        while len(bits) % 8 != 0 and len(bits) > 0:
            bits = bits[:-1]
        
        if not bits:
            return ""
        
        try:
            text_bytes = bytearray()
            for i in range(0, len(bits), 8):
                byte_bits = bits[i:i+8]
                if len(byte_bits) == 8:
                    byte_val = int(byte_bits, 2)
                    if byte_val != 0:
                        text_bytes.append(byte_val)
            
            return text_bytes.decode('utf-8', errors='ignore')
        except:
            return ""
    
    def _create_header(self, data_type: int, method: int, filename: str, data_size: int) -> str:
        start_pos = self.HEADER_SIZE
        end_pos = start_pos + data_size - 1
        
        header_bits = ""
        header_bits += self._int_to_bits(data_type, self.TYPE_BITS)
        header_bits += self._int_to_bits(method, self.METHOD_BITS)
        header_bits += self._string_to_bits(filename, self.FILENAME_BITS)
        header_bits += self._int_to_bits(start_pos, self.START_POS_BITS)
        header_bits += self._int_to_bits(end_pos, self.END_POS_BITS)
        
        return header_bits
    
    def _parse_header(self, header_bits: str) -> dict:
        if len(header_bits) < self.HEADER_SIZE:
            raise SteganographyError("Invalid header")
        
        pos = 0
        data_type = self._bits_to_int(header_bits[pos:pos + self.TYPE_BITS])
        pos += self.TYPE_BITS
        
        method = self._bits_to_int(header_bits[pos:pos + self.METHOD_BITS])
        pos += self.METHOD_BITS
        
        filename = self._bits_to_string(header_bits[pos:pos + self.FILENAME_BITS])
        pos += self.FILENAME_BITS
        
        start_pos = self._bits_to_int(header_bits[pos:pos + self.START_POS_BITS])
        pos += self.START_POS_BITS
        
        end_pos = self._bits_to_int(header_bits[pos:pos + self.END_POS_BITS])
        
        return {
            'data_type': data_type,
            'method': method,
            'filename': filename,
            'start_pos': start_pos,
            'end_pos': end_pos
        }
    
    def _hide_bits_in_image(self, image_path: str, all_bits: str, method: int) -> Image.Image:
        img = Image.open(image_path)
        if img.mode != 'RGB':
            img = img.convert('RGB')
        
        width, height = img.size
        pixels = list(img.getdata())
        positions = self._get_pixel_positions(width, height, method)
        
        bit_index = 0
        for pos in positions:
            if bit_index >= len(all_bits):
                break
                
            x, y = pos
            pixel_index = y * width + x
            r, g, b = pixels[pixel_index]
            
            if bit_index < len(all_bits):
                r = (r & 0xFE) | int(all_bits[bit_index])
                bit_index += 1
            
            if bit_index < len(all_bits):
                g = (g & 0xFE) | int(all_bits[bit_index])
                bit_index += 1
            
            if bit_index < len(all_bits):
                b = (b & 0xFE) | int(all_bits[bit_index])
                bit_index += 1
            
            pixels[pixel_index] = (r, g, b)
        
        img.putdata(pixels)
        return img
    
    def _extract_bits_from_image(self, image_path: str, method: int, bit_count: int) -> str:
        img = Image.open(image_path)
        if img.mode != 'RGB':
            img = img.convert('RGB')
        
        width, height = img.size
        pixels = list(img.getdata())
        positions = self._get_pixel_positions(width, height, method)
        
        bits = ""
        bit_index = 0
        
        for pos in positions:
            if bit_index >= bit_count:
                break
                
            x, y = pos
            pixel_index = y * width + x
            r, g, b = pixels[pixel_index]
            
            if bit_index < bit_count:
                bits += str(r & 1)
                bit_index += 1
            
            if bit_index < bit_count:
                bits += str(g & 1)
                bit_index += 1
            
            if bit_index < bit_count:
                bits += str(b & 1)
                bit_index += 1
        
        return bits
    
    def hide_text(self, image_path: str, text: str, output_path: str, method: int = 0) -> bool:
        try:
            if not os.path.exists(image_path):
                raise SteganographyError(f"Image {image_path} does not exist")
            
            img = Image.open(image_path)
            if img.mode != 'RGB':
                img = img.convert('RGB')
            
            width, height = img.size
            text_bits = ''.join(format(byte, '08b') for byte in text.encode('utf-8'))
            
            capacity = self._calculate_capacity(width, height, method)
            needed_bits = len(text_bits)
            
            if needed_bits > capacity:
                print(f"Text je príliš dlhý! Potreba: {needed_bits} bitov, kapacita: {capacity} bitov")
                return False
            
            print(f"Kapacita: {capacity} bitov, potreba: {needed_bits} bitov")
            
            header = self._create_header(0, method, "text_data", len(text_bits))
            all_bits = header + text_bits
            
            stego_image = self._hide_bits_in_image(image_path, all_bits, method)
            stego_image.save(output_path)
            
            print(f"Text ukrytý do: {output_path}")
            return True
            
        except Exception as e:
            print(f"Chyba: {e}")
            return False
    
    def hide_file(self, image_path: str, file_path: str, output_path: str, method: int = 0) -> bool:
        try:
            if not os.path.exists(image_path):
                raise SteganographyError(f"Image {image_path} does not exist")
            if not os.path.exists(file_path):
                raise SteganographyError(f"File {file_path} does not exist")
            
            img = Image.open(image_path)
            if img.mode != 'RGB':
                img = img.convert('RGB')
            
            width, height = img.size
            
            with open(file_path, 'rb') as f:
                file_data = f.read()
            
            file_bits = ''.join(format(byte, '08b') for byte in file_data)
            
            capacity = self._calculate_capacity(width, height, method)
            needed_bits = len(file_bits)
            
            if needed_bits > capacity:
                print(f"File is too large! Needed: {needed_bits} bits, capacity: {capacity} bits")
                return False
            
            print(f"Capacity: {capacity} bits, file size: {needed_bits} bits")
            
            filename = os.path.basename(file_path)
            header = self._create_header(1, method, filename, len(file_bits))
            all_bits = header + file_bits
            
            stego_image = self._hide_bits_in_image(image_path, all_bits, method)
            stego_image.save(output_path)
            
            print(f"File hidden in: {output_path}")
            return True
            
        except Exception as e:
            print(f"Chyba: {e}")
            return False
    
    def extract_data(self, stego_image_path: str, output_dir: str = ".") -> bool:
        try:
            if not os.path.exists(stego_image_path):
                raise SteganographyError(f"Image {stego_image_path} does not exist")
            
            os.makedirs(output_dir, exist_ok=True)
            
            header_bits = self._extract_bits_from_image(stego_image_path, 0, self.HEADER_SIZE)
            
            if len(header_bits) < self.HEADER_SIZE:
                raise SteganographyError("Not a steganographic image")
            
            header = self._parse_header(header_bits)
            
            print(f"Type: {'File' if header['data_type'] == 1 else 'Text'}")
            print(f"Method: {self.STORAGE_METHODS.get(header['method'], 'Unknown')}")
            print(f"Name: {header['filename']}")
            
            data_size = header['end_pos'] - header['start_pos'] + 1
            total_bits_needed = self.HEADER_SIZE + data_size
            
            all_bits = self._extract_bits_from_image(stego_image_path, header['method'], total_bits_needed)
            data_bits = all_bits[self.HEADER_SIZE:self.HEADER_SIZE + data_size]
            
            if header['data_type'] == 0:  #text
                text_bytes = bytearray()
                for i in range(0, len(data_bits), 8):
                    byte_bits = data_bits[i:i+8]
                    if len(byte_bits) == 8:
                        text_bytes.append(int(byte_bits, 2))
                
                text = text_bytes.decode('utf-8', errors='ignore')
                
                output_file = os.path.join(output_dir, "extracted_text.txt")
                with open(output_file, 'w', encoding='utf-8') as f:
                    f.write(text)
                
                print(f"Text extrahovaný do: {output_file}")
                
            else:  #file
                file_data = bytearray()
                for i in range(0, len(data_bits), 8):
                    byte_bits = data_bits[i:i+8]
                    if len(byte_bits) == 8:
                        file_data.append(int(byte_bits, 2))
                
                output_file = os.path.join(output_dir, header['filename'])
                with open(output_file, 'wb') as f:
                    f.write(file_data)
                
                print(f"Súbor extrahovaný do: {output_file}")
            
            return True
            
        except Exception as e:
            print(f"Chyba pri extrakcii: {e}")
            return False
    
    def analyze_image(self, image_path: str) -> dict:
        try:
            if not os.path.exists(image_path):
                raise SteganographyError(f"Obrázok {image_path} neexistuje")
            
            img = Image.open(image_path)
            if img.mode != 'RGB':
                img = img.convert('RGB')
            
            width, height = img.size
            
            info = {
                'width': width,
                'height': height,
                'total_pixels': width * height,
                'capacities': {}
            }
            
            for method in range(4):
                capacity_bits = self._calculate_capacity(width, height, method)
                capacity_bytes = capacity_bits // 8
                
                info['capacities'][method] = {
                    'method_name': self.STORAGE_METHODS[method],
                    'capacity_bits': capacity_bits,
                    'capacity_bytes': capacity_bytes
                }
            
            return info
            
        except Exception as e:
            print(f"Chyba pri analýze: {e}")
            return {}