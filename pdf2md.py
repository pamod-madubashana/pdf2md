#!/usr/bin/env python3
"""
Universal Subject Notes Generator
=================================

This script extracts text and images from all PDF files in the current directory
and creates summarized notes with HTML-formatted images using proper relative paths.

The script works with any subject - it detects PDFs that start with a subject name
(followed by an underscore) and processes them accordingly.

Features:
- Automatically detects subject PDFs in current directory
- Extracts text content from all PDFs
- Extracts all images from PDFs
- Creates organized directory structure by subject
- Generates markdown notes with HTML-formatted images
- Uses proper relative paths for portability
"""

import os
import re
import shutil
from pathlib import Path

# Try to import required libraries
try:
    import fitz  # PyMuPDF
    PDF_LIB_AVAILABLE = True
except ImportError:
    PDF_LIB_AVAILABLE = False
    print("Warning: PyMuPDF not available. Image extraction will be skipped.")
    print("Install with: pip install pymupdf")

def get_subject_name(filename):
    """Extract subject name from filename (part before first underscore)"""
    if '_' in filename:
        return filename.split('_')[0]
    else:
        # If no underscore, use the whole name without extension
        return Path(filename).stem

def setup_directories(subject_name):
    """Create necessary directories for organizing extracted content"""
    base_dir = f"{subject_name.lower()}_notes_md"
    dirs = [
        f"{base_dir}/notes",
        f"{base_dir}/images",
        f"{base_dir}/"
    ]
    
    for dir_path in dirs:
        os.makedirs(dir_path, exist_ok=True)
    
    print(f"✓ Created directory structure for {subject_name}")
    return base_dir

def extract_images_from_pdf(pdf_path, image_output_dir):
    """Extract all images from a PDF file"""
    if not PDF_LIB_AVAILABLE:
        print(f"Skipping image extraction for {pdf_path} (PyMuPDF not available)")
        return 0, ""
    
    try:
        doc = fitz.open(pdf_path)
        image_count = 0
        
        # Create a subdirectory for this PDF's images
        pdf_name = Path(pdf_path).stem
        pdf_image_dir = os.path.join(image_output_dir, pdf_name)
        os.makedirs(pdf_image_dir, exist_ok=True)
        
        for page_num in range(len(doc)):
            page = doc.load_page(page_num)
            image_list = page.get_images()
            
            for img_index, img in enumerate(image_list, start=1):
                xref = img[0]
                pix = fitz.Pixmap(doc, xref)
                
                # Save image
                image_filename = f"page_{page_num+1}_img_{img_index}.png"
                image_path = os.path.join(pdf_image_dir, image_filename)
                
                if pix.n < 5:  # Process RGB or grayscale images
                    pix.save(image_path)
                else:  # CMYK images need to be converted
                    pix = fitz.Pixmap(fitz.csRGB, pix)
                    pix.save(image_path)
                
                pix = None
                image_count += 1
        
        doc.close()
        return image_count, pdf_image_dir
    except Exception as e:
        print(f"Error extracting images from {pdf_path}: {e}")
        return 0, ""

def extract_text_from_pdf(pdf_path):
    """Extract all text from a PDF file"""
    if not PDF_LIB_AVAILABLE:
        return "[Text extraction skipped - PyMuPDF not available]"
    
    try:
        doc = fitz.open(pdf_path)
        text = ""
        
        for page_num in range(len(doc)):
            page = doc.load_page(page_num)
            text += f"\n--- Page {page_num + 1} ---\n"
            text += page.get_text("text")
        
        doc.close()
        return text
    except Exception as e:
        print(f"Error extracting text from {pdf_path}: {e}")
        return f"[Error extracting text: {e}]"

def create_complete_note_with_images(pdf_path, note_output_dir, image_output_dir):
    """Create a complete note with all content and images from a PDF"""
    print(f"Processing: {pdf_path}")
    
    # Extract text
    text_content = extract_text_from_pdf(pdf_path)
    
    # Extract images
    image_count, pdf_image_dir = extract_images_from_pdf(pdf_path, image_output_dir)
    
    # Create note
    note_filename = f"{Path(pdf_path).stem}_complete_note.txt"
    note_path = os.path.join(note_output_dir, note_filename)
    
    with open(note_path, 'w', encoding='utf-8') as f:
        f.write(f"COMPLETE NOTE FOR: {Path(pdf_path).name}\n")
        f.write("=" * 60 + "\n\n")
        f.write(f"Total Images Extracted: {image_count}\n")
        f.write(f"Images Location: {pdf_image_dir}\n\n")
        
        if image_count > 0:
            f.write("IMAGE REFERENCES:\n")
            f.write("-" * 20 + "\n")
            # List all extracted images
            for root, dirs, files in os.walk(pdf_image_dir):
                for file in files:
                    if file.endswith('.png'):
                        f.write(f"  - {file}\n")
            f.write("\n")
        
        f.write("CONTENT:\n")
        f.write("-" * 20 + "\n")
        f.write(text_content)
    
    print(f"Created complete note for: {pdf_path}")
    print(f"  - Extracted {image_count} images to: {pdf_image_dir}")
    print(f"  - Note saved as: {note_path}")
    print()
    
    return image_count

def create_summary_with_html_images(pdf_name, note_content, image_source_dir, image_dest_dir):
    """Create a summary note with images using HTML formatting"""
    
    # Create the markdown content
    markdown_content = f"# {pdf_name} - Summarized Short Note\n\n"
    
    # Add overview section
    markdown_content += "## Overview\n\n"
    markdown_content += "This document contains a comprehensive summary with all relevant images included.\n\n"
    
    # Process the note content and identify key sections with images
    lines = note_content.split('\n')
    current_page = None
    page_content = []
    
    # Get all images for this PDF
    image_files = []
    if os.path.exists(image_source_dir):
        image_files = [f for f in os.listdir(image_source_dir) if f.endswith('.png')]
    
    # Create a mapping of pages to images
    page_image_map = {}
    for image_file in image_files:
        if image_file.startswith('page_'):
            try:
                page_num = int(image_file.split('_')[1])
                if page_num not in page_image_map:
                    page_image_map[page_num] = []
                page_image_map[page_num].append(image_file)
            except:
                pass
    
    # Process content by pages
    for line in lines:
        if line.startswith('--- Page '):
            # Save previous page content if exists
            if current_page and page_content:
                # Add page content
                markdown_content += f"### Page {current_page}\n\n"
                page_text = '\n'.join(page_content).strip()
                if page_text:
                    markdown_content += f"{page_text}\n\n"
                
                # Add relevant images for this page if they exist
                page_num = int(current_page)
                if page_num in page_image_map:
                    for image_file in page_image_map[page_num]:
                        # Copy image to destination directory
                        src_image_path = os.path.join(image_source_dir, image_file)
                        dest_image_path = os.path.join(image_dest_dir, image_file)
                        if os.path.exists(src_image_path):
                            shutil.copy2(src_image_path, dest_image_path)
                            # Add image reference with HTML formatting
                            image_dir_name = os.path.basename(image_dest_dir)
                            markdown_content += f'<p align="center">\n  <img src="{image_dir_name}/{image_file}" alt="Page {page_num} Image" width="500"/>\n</p>\n\n'
                
                markdown_content += "---\n\n"
            
            # Start new page
            current_page = line.replace('--- Page ', '').replace(' ---', '')
            page_content = []
        else:
            page_content.append(line)
    
    # Don't forget the last page
    if current_page and page_content:
        markdown_content += f"### Page {current_page}\n\n"
        page_text = '\n'.join(page_content).strip()
        if page_text:
            markdown_content += f"{page_text}\n\n"
        
        # Add relevant images for this page if they exist
        page_num = int(current_page)
        if page_num in page_image_map:
            for image_file in page_image_map[page_num]:
                # Copy image to destination directory
                src_image_path = os.path.join(image_source_dir, image_file)
                dest_image_path = os.path.join(image_dest_dir, image_file)
                if os.path.exists(src_image_path):
                    shutil.copy2(src_image_path, dest_image_path)
                    # Add image reference with HTML formatting
                    image_dir_name = os.path.basename(image_dest_dir)
                    markdown_content += f'<p align="center">\n  <img src="{image_dir_name}/{image_file}" alt="Page {page_num} Image" width="500"/>\n</p>\n\n'
    
    return markdown_content

def discover_subject_pdfs():
    """Discover PDF files grouped by subject name"""
    pdf_files = [f for f in os.listdir('.') if f.endswith('.pdf')]
    
    # Group PDFs by subject
    subjects = {}
    for pdf_file in pdf_files:
        subject_name = get_subject_name(pdf_file)
        if subject_name not in subjects:
            subjects[subject_name] = []
        subjects[subject_name].append(pdf_file)
    
    return subjects

def process_subject_pdfs(subject_name, pdf_files):
    """Process all PDFs for a specific subject"""
    
    # Setup directories for this subject
    base_dir = setup_directories(subject_name)
    
    note_output_dir = f"{base_dir}/notes"
    image_output_dir = f"{base_dir}/images"
    summary_output_dir = f"{base_dir}"
    
    total_images = 0
    
    # Process each PDF for this subject
    for pdf_file in pdf_files:
        if os.path.exists(pdf_file):
            try:
                # Create complete note with images
                image_count = create_complete_note_with_images(pdf_file, note_output_dir, image_output_dir)
                total_images += image_count
                
                # Create summarized note with HTML images
                note_file = f"{Path(pdf_file).stem}_complete_note.txt"
                note_path = os.path.join(note_output_dir, note_file)
                
                if os.path.exists(note_path):
                    with open(note_path, 'r', encoding='utf-8') as f:
                        note_content = f.read()
                    
                    # Setup image directories
                    image_source_dir = os.path.join(image_output_dir, Path(pdf_file).stem)
                    image_dest_dir = os.path.join(summary_output_dir, Path(pdf_file).stem)
                    os.makedirs(image_dest_dir, exist_ok=True)
                    
                    # Create summary with HTML images
                    summary_content = create_summary_with_html_images(
                        Path(pdf_file).stem, note_content, image_source_dir, image_dest_dir
                    )
                    
                    # Save the summary note
                    summary_file = f"{Path(pdf_file).stem}_summary.md"
                    summary_path = os.path.join(summary_output_dir, summary_file)
                    
                    with open(summary_path, 'w', encoding='utf-8') as f:
                        f.write(summary_content)
                    
                    print(f"Created summary note with HTML images: {summary_path}")
            except Exception as e:
                print(f"Error processing {pdf_file}: {e}")
        else:
            print(f"File not found: {pdf_file}")
    
    print(f"\nTotal images extracted for {subject_name}: {total_images}")
    return total_images

def create_index_files(subject_name, pdf_files):
    """Create index files for easy navigation"""
    
    base_dir = f"{subject_name.lower()}_notes_md"
    summary_output_dir = f"{base_dir}"
    
    # Prepare file list
    pdf_entries = []
    for pdf_file in pdf_files:
        pdf_name_stem = Path(pdf_file).stem
        summary_file = f"{pdf_name_stem}_summary.md"
        pdf_entries.append((pdf_name_stem.replace('_', ' '), summary_file))
    
    # Create HTML index
    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{subject_name} Summarized Notes with Images</title>
    <style>
        body {{
            font-family: Arial, sans-serif;
            margin: 20px;
            background-color: #f5f5f5;
        }}
        h1 {{
            color: #333;
            text-align: center;
        }}
        .container {{
            max-width: 800px;
            margin: 0 auto;
            background-color: white;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        .pdf-section {{
            margin-bottom: 30px;
            padding: 15px;
            border: 1px solid #ddd;
            border-radius: 5px;
        }}
        .pdf-title {{
            font-size: 1.2em;
            font-weight: bold;
            color: #007acc;
            margin-bottom: 10px;
        }}
        .pdf-links a {{
            display: inline-block;
            margin-right: 15px;
            color: #007acc;
            text-decoration: none;
        }}
        .pdf-links a:hover {{
            text-decoration: underline;
        }}
        .summary {{
            background-color: #e9f7fe;
            padding: 15px;
            border-radius: 5px;
            margin-bottom: 20px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>{subject_name} PDF Summarized Notes with Images</h1>
        
        <div class="summary">
            <p>This directory contains summarized notes for all {subject_name} PDFs with images included.</p>
        </div>
"""
    
    for pdf_name, summary_file in pdf_entries:
        html_content += f"""
        <div class="pdf-section">
            <div class="pdf-title">{pdf_name}</div>
            <div class="pdf-links">
                <a href="{summary_file}">Summary Note</a>
            </div>
        </div>
"""
    
    html_content += """
    </div>
</body>
</html>
"""
    
    # Save HTML index
    html_path = os.path.join(summary_output_dir, "index.html")
    try:
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
    except Exception as e:
        print(f"Error writing HTML index: {e}")
    
    # Create Markdown index
    md_content = f"""# {subject_name} PDF Summarized Notes with Images

This directory contains summarized notes for all {subject_name} PDFs with images included.

## Contents:

"""
    
    for pdf_name, summary_file in pdf_entries:
        md_content += f"1. [{pdf_name}]({summary_file})\n"
    
    md_content += f"""

## How to Use:

Each PDF has been processed to create a summarized note with relevant images included.

## Features:

- All text content extracted from the PDFs
- Relevant images copied and referenced in the documents
- Organized by pages for easy navigation
- Clean formatting for better readability
"""
    
    # Save Markdown index
    try:
        md_path = os.path.join(summary_output_dir, "index.md")
        with open(md_path, 'w', encoding='utf-8') as f:
            f.write(md_content)
    except Exception as e:
        print(f"Error writing Markdown index: {e}")
    
    # Create README
    readme_content = f"""# {subject_name} Summarized Notes with Images

This package contains summarized notes extracted from {len(pdf_files)} {subject_name} PDF files. Each note includes both text content and relevant images organized by page.

## Contents

- {len(pdf_files)} summarized notes with images for {subject_name} PDFs
- Images organized in subdirectories for each PDF
- HTML and Markdown index files for easy navigation

## Directory Structure

```
{subject_name.lower()}_notes_md/
├── notes/                          # Complete text notes
├── images/                         # Extracted images organized by PDF
├── notes_with_images/   # Final markdown notes with HTML images
│   ├── PDF_NAME_summary.md
│   ├── PDF_NAME/
│   └── ... (similar structure for all PDFs)
│   ├── index.html
│   └── index.md
```

## How to Use

1. **Viewing Notes with Images**:
   - Open any of the `_summary.md` files in a markdown viewer or editor that supports image display
   - The images are referenced directly in the markdown files and will display inline with the content
   - Navigate through the content by pages

2. **Accessing Individual Images**:
   - Each PDF's images are stored in a dedicated subdirectory
   - Images are named with the pattern `page_X_img_Y.png` where X is the page number and Y is the image sequence on that page

3. **Navigation**:
   - Use `index.html` for a web-based navigation interface
   - Use `index.md` for a markdown-based list of all notes

## Features

- **Complete Content**: All text content from the original PDFs has been extracted
- **Visual Context**: Relevant images are included to provide visual context for the topics
- **Organized Structure**: Content is organized by pages for easy reference
- **Easy Navigation**: Index files help you quickly find the content you need
- **Enhanced Visual Presentation**: Images use HTML formatting with center alignment and consistent width

## Notes

- The images are saved in PNG format for compatibility
- Image references in the markdown files use relative paths to the image directories
- All content has been preserved from the original PDFs, organized for better readability
"""
    
    # Save README
    readme_path = os.path.join(summary_output_dir, "README.md")
    with open(readme_path, 'w', encoding='utf-8') as f:
        f.write(readme_content)
    
    print(f"✓ Created index files (HTML, Markdown) and README for {subject_name}")

def cleanup_old_files():
    """Remove old Python files that are no longer needed"""
    old_items = [
        "ensa_notes_md/notes",
        "ensa_notes_md/images",
    ]
    
    for item in old_items:
        if os.path.exists(item):
            try:
                if os.path.isfile(item):
                    os.remove(item)
                    print(f"✓ Removed old file: {item}")
                elif os.path.isdir(item):
                    shutil.rmtree(item)
                    print(f"✓ Removed old folder: {item}")
            except Exception as e:
                print(f"✗ Could not remove {item}: {e}")

def main():
    """Main function to run the universal subject notes generation process"""
    print("Universal Subject Notes Generator")
    print("=================================")
    print("This script will extract content from all subject PDFs and create summarized notes with images.")
    print()
    
    # Check if required libraries are available
    if not PDF_LIB_AVAILABLE:
        print("Warning: PyMuPDF library not found. Image extraction will be skipped.")
        print("To install PyMuPDF, run: pip install pymupdf")
        print()
        response = input("Continue without image extraction? (y/n): ")
        if response.lower() != 'y':
            print("Exiting...")
            return
    
    try:
        # Discover subject PDFs
        subjects = discover_subject_pdfs()
        
        if not subjects:
            print("No PDF files found in the current directory.")
            return
        
        print(f"Found {len(subjects)} subject(s): {', '.join(subjects.keys())}")
        print()
        
        # Process each subject
        overall_total_images = 0
        for subject_name, pdf_files in subjects.items():
            print(f"Processing subject: {subject_name}")
            print(f"Found {len(pdf_files)} PDF(s) for this subject")
            print("-" * 50)
            
            # Process all PDFs for this subject
            total_images = process_subject_pdfs(subject_name, pdf_files)
            overall_total_images += total_images
            
            # Create index files for this subject
            create_index_files(subject_name, pdf_files)
            
            print()
        
        # Cleanup old files
        cleanup_old_files()
        
        # Final summary
        print("\n" + "="*60)
        print("PROCESS COMPLETED SUCCESSFULLY")
        print("="*60)
        print(f"Processed {len(subjects)} subject(s) with {overall_total_images} total images extracted")
        print()
        
        for subject_name in subjects.keys():
            base_dir = f"{subject_name.lower()}_notes_md"
            print(f"{subject_name} output location: {base_dir}/")
            print(f"  - Complete text notes in: {base_dir}/notes/")
            print(f"  - Extracted images in: {base_dir}/images/")
            print(f"  - Summarized notes with HTML images in: {base_dir}/")
            print()
        
        print("To view the notes:")
        print("1. Open any subject's index.html in a web browser")
        print("   OR")
        print("2. Open any subject's index.md in a markdown viewer")
        print()
        print("Enjoy your subject notes!")
        
    except Exception as e:
        print(f"Error during processing: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
