"""Optional rebuild with reportlab 4.4.10. The generated files are bundled."""
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas

base = Path(__file__).parent / 'policies'
base.mkdir(exist_ok=True)

def write(name, published, start, end, rate, extra=None):
    pdf=Canvas(str(base/(name+'.pdf')),pagesize=(595,760),invariant=True)
    pdf.setTitle(name+' | Merchant processing fees')
    def line(y,t,size=13,bold=False,color='#163148'):
        pdf.setFillColor(color)
        pdf.setFont('Helvetica-Bold' if bold else 'Helvetica',size)
        assert pdf.stringWidth(t,pdf._fontname,size)<496
        pdf.drawString(50,y,t)
    for page in (1,2):
        line(700,'PAYMENT COPILOT     /     POLICY LIBRARY',11,True,'#0b7666')
        line(634,'Merchant processing fees' if page==1 else 'Schedule A',29,True)
        if page==1:
            line(587,'Policy reference   '+name,16,True)
            line(543,'Published on '+published)
            line(487,'This schedule applies to INR merchant payments.')
            line(458,'Use the payment capture date to select the applicable fee.')
            line(429,'For the fee and its effective dates, see Schedule A on page 2.')
        else:
            line(575,'Section 1    /    Scope',15,True)
            line(540,'Single domestic payment, with no refund or adjustment.')
            line(475,'Section 2    /    Pricing',15,True)
            line(440,'Processing fee '+rate+'%')
            line(401,'Deduct the fee from the gross payment to calculate the net credit.')
            line(315,'Section 3    /    Amendment',15,True)
            if start:line(280,'Effective from '+start)
            if extra:line(251,'Effective from '+extra)
            line(210,'Valid through '+end)
        line(46,'Illustrative policy     /     '+name+'                                              '+str(page)+' of 2',11)
        pdf.showPage()
    pdf.save()

write('FEE-01','2025-12-15','2026-01-01','2026-10-31','2.50')
for name,start,extra in [('FEE-02','2026-11-01',None),('MISSING',None,None),
                         ('CONFLICT','2026-11-01','2026-10-20'),('OVERLAP','2026-10-20',None)]:
    write(name,'2026-10-15',start,'2027-03-31','2.00',extra)
