import logging
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

logger = logging.getLogger(__name__)

def create_pdf_form(output_file):
    # Define A4 page size
    page_width, page_height = A4

    # Create a canvas
    c = canvas.Canvas(output_file, pagesize=A4)

    # Title (Transparent)
    title_x = 50  # Slightly adjusted for A4 layout
    title_y = page_height - 100
    title_width = 495  # Wider for A4
    title_height = 30
    c.setStrokeColorRGB(0, 0, 0, alpha=0)  # Transparent border
    c.setFillColorRGB(1, 1, 1, alpha=0)  # Transparent background
    c.rect(title_x, title_y, title_width, title_height, stroke=1, fill=1)
    c.setFillColorRGB(0, 0, 0)
    c.drawString(title_x + 8, title_y + 10, "Title")  # Placeholder text

    # Description (Transparent)
    description_x = 50
    description_y = page_height - 150
    description_width = 495
    description_height = 60
    c.setStrokeColorRGB(0, 0, 0, alpha=0)  # Transparent border
    c.setFillColorRGB(1, 1, 1, alpha=0)  # Transparent background
    c.rect(description_x, description_y, description_width, description_height, stroke=1, fill=1)
    c.setFillColorRGB(0, 0, 0)
    c.drawString(description_x + 8, description_y + 30, "Description")  # Placeholder text

    # Ingredients (Transparent)
    ingredients_x = 50
    ingredients_y = page_height - 280
    ingredients_width = 200
    ingredients_height = 150
    c.setStrokeColorRGB(0, 0, 0, alpha=0)  # Transparent border
    c.setFillColorRGB(1, 1, 1, alpha=0)  # Transparent background
    c.rect(ingredients_x, ingredients_y, ingredients_width, ingredients_height, stroke=1, fill=1)
    c.setFillColorRGB(0, 0, 0)
    c.drawString(ingredients_x + 8, ingredients_y + 130, "Ingredients")  # Placeholder text

    # Amounts (Transparent)
    amounts_x = 275
    amounts_y = page_height - 280
    amounts_width = 120
    amounts_height = 150
    c.setStrokeColorRGB(0, 0, 0, alpha=0)  # Transparent border
    c.setFillColorRGB(1, 1, 1, alpha=0)  # Transparent background
    c.rect(amounts_x, amounts_y, amounts_width, amounts_height, stroke=1, fill=1)
    c.setFillColorRGB(0, 0, 0)
    c.drawString(amounts_x + 8, amounts_y + 130, "Amounts")  # Placeholder text

    # Steps (Transparent)
    steps_x = 420
    steps_y = page_height - 280
    steps_width = 120
    steps_height = 150
    c.setStrokeColorRGB(0, 0, 0, alpha=0)  # Transparent border
    c.setFillColorRGB(1, 1, 1, alpha=0)  # Transparent background
    c.rect(steps_x, steps_y, steps_width, steps_height, stroke=1, fill=1)
    c.setFillColorRGB(0, 0, 0)
    c.drawString(steps_x + 8, steps_y + 130, "Steps")  # Placeholder text

    # Footer area for hashtags
    footer_x = 50
    footer_y = 20  # Bottom margin
    footer_width = 495
    footer_height = 30
    c.setStrokeColorRGB(0, 0, 0, alpha=0)  # Transparent border
    c.setFillColorRGB(1, 1, 1, alpha=0)  # Transparent background
    c.rect(footer_x, footer_y, footer_width, footer_height, stroke=1, fill=1)
    c.setFillColorRGB(0, 0, 0)
    c.drawCentredString(footer_x + footer_width / 2, footer_y + 10, "Hashtags")  # Placeholder text

    # Save the PDF
    c.save()

# Example usage
output_file = "output_form_transparent_A4.pdf"
create_pdf_form(output_file)
logger.info("PDF form created: %s", output_file)
