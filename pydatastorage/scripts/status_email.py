import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

address_book = ['tin@byg.dtu.dk']
msg = MIMEMultipart()    
sender = 'tin@byg.dtu.dk'
subject = "Weekly station status"

body = """
{0} Status:
------------------

Period: {1} to {2} (one week)
Newest slice registered: {3}, {4}, {5}

Statistics for the past week:
Number of slices:           {6}
Number of slices pr. day:   {7}
Number of Measurements:     {8}
Number of SensorProperties: {9}
"""

#body = body.format(station_name,
#                   start_time,
#                   end_time,
#                   slice_time,
#                   protocol,
#                   n_data,
#                   n_slices,
#                   n_slices/n_days,
#                   n_measurements,
#                   n_sensorproperties)

                   
msg['From'] = sender
msg['To'] = ','.join(address_book)
msg['Subject'] = subject
msg.attach(MIMEText(body, 'plain'))
text=msg.as_string()
print text

# Send the message via our SMTP server SSL protocol
# THIS DOES NOT AUTHENTICATE CORRECTLY... DUE TO VIRUS SCAN???
#s = smtplib.SMTP_SSL('mail.dtu.dk', 465, timeout=10)
#print "Created the connection."
#s.login('thin', 'XXXX')
#print "Logged in successfully."

# Setup using STARTTLS
# THIS IS BLOCKED BY McAfee virsusscan
s = smtplib.SMTP('mail.dtu.dk', 587)
print "Created the connection."
smtpserver.ehlo()
smtpserver.starttls()
smtpserver.ehlo()
print "Sent starttls command"
s.login('thin', 'XXXX')
print "Logged in successfully."

# gmail setup
# THIS WORKS
# s = smtplib.SMTP_SSL('smtp.gmail.com', 465)
# s.login('thomas@i-n.dk', 'XXXX')

s.sendmail(sender,address_book, text)
print "Sent the email."
s.quit()   





                   
                   
