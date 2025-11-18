import logging
import os 
import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from PyPDF2 import PdfReader, PdfWriter
import io
import textwrap

logger = logging.getLogger(__name__)

# Paths to the font files
title_font_path = os.path.join('S:/recipe_populator/fonts/TitleFont.ttf')
description_font_path = os.path.join('S:/recipe_populator/fonts/DescriptionFont.ttf')
lists_font_path = os.path.join('S:/recipe_populator/fonts/ListsFont.ttf')
steps_font_path = os.path.join('S:/recipe_populator/fonts/StepsFont.ttf')
tags_font_path = os.path.join('S:/recipe_populator/fonts/TagsFont.ttf')
attn_font_path = os.path.join('S:/recipe_populator/fonts/AttnFont.ttf')

# Register the fonts
pdfmetrics.registerFont(TTFont('TitleFont', title_font_path))
pdfmetrics.registerFont(TTFont('DescriptionFont', description_font_path))
pdfmetrics.registerFont(TTFont('ListsFont', lists_font_path))
pdfmetrics.registerFont(TTFont('StepsFont', steps_font_path))
pdfmetrics.registerFont(TTFont('TagsFont', tags_font_path))
pdfmetrics.registerFont(TTFont('AttnFont', attn_font_path))

# Constants
PAGE_WIDTH, PAGE_HEIGHT = 595, 842  # A4 dimensions in points
FOOTER_MARGIN = 50
STEP_Y_START = 590
MIN_DESCRIPTION_HEIGHT = 140  # Ensure at least 140 points for description area

# Highlight keywords with specific colors
def highlight_keywords(canvas, line, x, y):
    amber_keywords = ['NOTE:', 'IMPORTANT:', 'SEE SUB RECIPE:']
    red_keywords = ['CAUTION:', 'ATTENTION:']
    words = line.split(' ')
    x_offset = x

    for word in words:
        if any(word.startswith(keyword) for keyword in amber_keywords + red_keywords):
            keyword_color = (
                HexColor("#F59E0B") if any(word.startswith(keyword) for keyword in amber_keywords)
                else HexColor("#DC2626")
            )
            canvas.setFont('AttnFont', 15)
            canvas.setFillColor(keyword_color)
            keyword_part = word.split(":")[0] + ":"
            canvas.drawString(x_offset, y, keyword_part)
            x_offset += canvas.stringWidth(keyword_part, "AttnFont", 15)
            canvas.setFont('StepsFont', 13)
            canvas.setFillColor(HexColor("#000000"))
            if len(word.split(":")) > 1:
                canvas.drawString(x_offset, y, word.split(":")[1])
                x_offset += canvas.stringWidth(word.split(":")[1] + " ", "StepsFont", 13)
        else:
            canvas.setFont('StepsFont', 13)
            canvas.setFillColor(HexColor("#000000"))
            canvas.drawString(x_offset, y, word)
            x_offset += canvas.stringWidth(word + " ", "StepsFont", 13)

# Function to process steps with indentation and line breaks
def process_steps_with_indentation_and_spacing(steps_text, max_line_length=38):
    steps_lines = []
    current_number = None
    for line in steps_text.split('/'):
        if '//' in line:
            parts = line.split('//')
            for part in parts:
                steps_lines.extend(textwrap.wrap(part.strip(), width=max_line_length))
            steps_lines.append("")  # Add a blank line for '//'
            current_number = None
        else:
            if line.strip().startswith(tuple(f"{i}." for i in range(1, 10))):
                current_number = True
                steps_lines.append(line.strip())
            else:
                if current_number:
                    steps_lines.append(f"    {line.strip()}")
                else:
                    steps_lines.append(line.strip())
    return steps_lines

# Function to format hashtags
def format_hashtags(tags_text):
    if not tags_text:
        return ""
    hashtags = tags_text.split('#')[1:]  # Remove the first empty split
    return "#" + " #".join(tag.strip() for tag in hashtags)

# Function to create the filled PDF from CSV data
def fill_pdf_from_csv(csv_file, template_pdf, output_folder):
    df = pd.read_csv(csv_file)
    
    for index, row in df.iterrows():
        pdf_reader = PdfReader(template_pdf)
        pdf_writer = PdfWriter()
        pdf_page = pdf_reader.pages[0]
        
        packet = io.BytesIO()
        can = canvas.Canvas(packet, pagesize=(PAGE_WIDTH, PAGE_HEIGHT))
        
        # Title
        can.setFont('TitleFont', 25)
        title_color = HexColor("#1D4ED8")
        can.setFillColor(title_color)
        can.drawString(28, 790, row['Title {form field}'])

        # Description
        can.setFont('DescriptionFont', 13)
        can.setFillColor(HexColor("#000000"))
        description_text = row['Description {form field}']
        description_lines = textwrap.wrap(description_text, width=105)
        description_y_offset = 760
        for line in description_lines:
            can.drawString(40, description_y_offset, line)
            description_y_offset -= 15

        # Ensure minimum height for the description container
        description_height = max(len(description_lines) * 15, MIN_DESCRIPTION_HEIGHT)
        header_y = 760 - description_height - 20

        # Headers
        can.setFont('TitleFont', 19)
        can.setFillColor(title_color)
        can.drawString(30, header_y, "Ingredients")
        can.drawString(215, header_y, "Qty")
        can.drawString(320, header_y, "Steps")

        # Ingredients, amounts, and steps
        ingredients_y_offset = header_y - 30
        ingredients = row['ingredients_list'].split(',')
        amounts = row['amount_list'].split(',')
        steps = process_steps_with_indentation_and_spacing(row['steps_list']) if pd.notna(row['steps_list']) else []

        # Set font and draw ingredients and amounts
        for ingredient, amount in zip(ingredients, amounts):
            can.setFont('ListsFont', 15)  # Ensure font consistency
            can.setFillColor(HexColor("#000000"))  # Ensure default black color
            can.drawString(30, ingredients_y_offset, ingredient.strip())
            # Right-align the amounts in the column
            amount_width = can.stringWidth(amount.strip(), "ListsFont", 15)
            can.drawString(175 + 70 - amount_width, ingredients_y_offset, amount.strip())
            ingredients_y_offset -= 20

        # Steps
        steps_y_offset = header_y - 30
        can.setFont('StepsFont', 13)  # Reduced font size for steps
        for step in steps:
            highlight_keywords(can, step, 320, steps_y_offset)
            steps_y_offset -= 16

        # Hashtags
        hashtags = format_hashtags(row['tags_list'])
        can.setFont('TagsFont', 18)
        can.setFillColor(HexColor("#94A3B8"))
        can.drawCentredString(PAGE_WIDTH / 2, 35, hashtags)

        # Save PDF
        can.save()
        packet.seek(0)
        new_pdf = PdfReader(packet)
        pdf_page.merge_page(new_pdf.pages[0])
        pdf_writer.add_page(pdf_page)

        output_pdf_path = f"{output_folder}/filled_pdf_{index + 1}.pdf"
        with open(output_pdf_path, 'wb') as output_pdf:
            pdf_writer.write(output_pdf)
        logger.info("Created filled PDF: %s", output_pdf_path)

# Example usage
csv_file = 'S:/recipe_populator/recipe_input/pdf_form_table.csv'
template_pdf = 'S:/recipe_populator/output_form_transparent_A4.pdf'
output_folder = 'S:/recipe_populator/recipe_output'

fill_pdf_from_csv(csv_file, template_pdf, output_folder)
