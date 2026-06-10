from datetime import datetime, timedelta
DATE_STR = (datetime.now()-timedelta(days=1)).strftime("%Y%m%d")
print(DATE_STR)