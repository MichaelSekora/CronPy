import time
import datetime
import re

class CronPy:
    """
    A simple cron expression matcher in Python.

    This class provides utilities to check whether a given
    Unix timestamp matches a cron expression (like "*/5 * * * *").

    Supported features:
      - Standard 5-part cron expressions: MIN HOUR DOM MONTH DOW
      - Aliases like @hourly, @daily, @weekly, @monthly, @yearly
      - Numeric values, ranges, lists, wildcards, and step values (e.g. */5)
      - Month and weekday names (e.g. JAN, FEB, MON, TUE)

    Example:
        >>> from cronpy import CronPy
        >>> CronPy.getmatch("*/5 * * * *")
        True   # if current minute divisible by 5

        >>> CronPy.getmatch("@daily", 1735862400)
        True   # matches timestamp at midnight
    """
    def __init__(self):
        pass

    @staticmethod
    def _array_of_values_from_cronelement(cronelement, element_type, minvalue, maxvalue):
        """
        Expand a single cron field (minute, hour, day, etc.) into a list of valid values.

        Args:
            cronelement (str): The cron field (e.g. "*/5", "1-10", "*", "JAN", "MON").
            element_type (str): One of "MINUTE", "HOUR", "DOM", "MONTH", "DOW".
            minvalue (int): The minimum allowed integer for this field.
            maxvalue (int): The maximum allowed integer for this field.

        Returns:
            list[int]: A list of integers representing allowed values.

        Notes:
            - Supports wildcards (*) and step values (e.g. "*/5").
            - Supports ranges (e.g. "1-10").
            - Supports month and weekday names (JAN–DEC, MON–SUN).
        """
        values = []
    
        month_translate = {
            "JAN": 1, "FEB": 2, "MAR": 3, "APR": 4,
            "MAY": 5, "JUN": 6, "JUL": 7, "AUG": 8,
            "SEP": 9, "OCT": 10, "NOV": 11, "DEC": 12
        }
    
        weekday_translate = {
            "MON": 1, "DIE": 2, "MIT": 3, "DON": 4,
            "FRI": 5, "SAT": 6, "SUN": 7
        }
    
        # Split by "/"
        if "/" in cronelement:
            cronelement_value, interval = cronelement.split("/", 1)
            cronelement_interval = max(1, int(interval))
        else:
            cronelement_value = cronelement
            cronelement_interval = 1
    
        # Handle "*"
        if cronelement_value == "*":
            if element_type == "DOW":
                maxvalue = 6
            cronelement_value_array = list(range(minvalue, maxvalue + 1))
        else:
            cronelement_value_array = cronelement_value.split(",")
    
        for val in cronelement_value_array:
            val = str(val).upper()   # ✅ ensure it's a string
    
            if "-" in val:
                from_value_pre, to_value_pre = val.split("-", 1)
            else:
                from_value_pre, to_value_pre = val, ""

            # Translate months/days if needed
            if element_type == "MONTH":
                from_value = month_translate.get(from_value_pre, from_value_pre)
                to_value = month_translate.get(to_value_pre, -1) if to_value_pre else -1
            elif element_type == "DOW":
                from_value = weekday_translate.get(from_value_pre, from_value_pre)
                to_value = weekday_translate.get(to_value_pre, -1) if to_value_pre else -1
            else:
                from_value = from_value_pre
                to_value = to_value_pre if to_value_pre else -1

            # Convert to integers
            try:
                from_value = int(from_value)
            except ValueError:
                continue
            try:
                to_value = int(to_value)
            except ValueError:
                to_value = -1

            from_value = min(max(from_value, minvalue), maxvalue)

            if to_value > from_value:
                to_value = min(to_value, maxvalue)
                for i in range(from_value, to_value + 1):
                    if i % cronelement_interval == 0:
                        values.append(int(i))
            else:
                if from_value % cronelement_interval == 0:
                    values.append(int(from_value))

        return values

    @staticmethod
    def getmatch(cronstring, input_unixtime=None):
        """
        Check if a cron expression matches a given time.

        Args:
            cronstring (str): A cron expression or alias.
                Examples:
                  - "*/5 * * * *"   → every 5 minutes
                  - "0 0 * * *"    → every day at midnight
                  - "@hourly"      → alias for "0 * * * *"
            input_unixtime (int, optional): A Unix timestamp.
                Defaults to the current system time.

        Returns:
            bool or str: True if the cron expression matches the given time,
            False otherwise. Returns an error string if the expression is invalid.

        Example:
            >>> CronPy.getmatch("0 0 * * *")
            True   # if it's currently midnight

            >>> CronPy.getmatch("@weekly", 1609459200)
            True   # if the given timestamp is a Sunday midnight
        """
        if cronstring == "@yearly" or cronstring == "@annually":
            cronstring = "0 0 1 1 *"
        elif cronstring == "@monthly":
            cronstring = "0 0 1 * *"
        elif cronstring == "@weekly":
            cronstring = "0 0 * * 0"
        elif cronstring == "@daily":
            cronstring = "0 0 * * *"
        elif cronstring == "@hourly":
            cronstring = "0 * * * *"

        if input_unixtime is None:
            input_unixtime = int(time.time())

        cronstring = cronstring.strip()
        if "  " in cronstring or cronstring.count(" ") < 4:
            return False  # syntax error

        cronstring_array = cronstring.split(" ", 4)

        dt = datetime.datetime.fromtimestamp(input_unixtime)
        input_minute = dt.minute
        input_hour = dt.hour
        input_day_of_the_month = dt.day
        input_month = dt.month
        input_day_of_the_week = dt.weekday()  # Monday=0 ... Sunday=6

        cron_minute_arr = CronPy._array_of_values_from_cronelement(cronstring_array[0], "MINUTE", 0, 59)
        cron_hour_arr = CronPy._array_of_values_from_cronelement(cronstring_array[1], "HOUR", 0, 23)
        cron_day_of_the_month_arr = CronPy._array_of_values_from_cronelement(cronstring_array[2], "DOM", 1, 31)
        cron_month_arr = CronPy._array_of_values_from_cronelement(cronstring_array[3], "MONTH", 1, 12)
        cron_day_of_the_week_arr = CronPy._array_of_values_from_cronelement(cronstring_array[4], "DOW", 0, 7)

        match = True
        if input_minute not in cron_minute_arr:
            match = False
        if input_hour not in cron_hour_arr:
            match = False

        if cronstring_array[2] == "*":  # DOW strict match if DOM="*"
            if input_day_of_the_week not in cron_day_of_the_week_arr:
                match = False

        if cronstring_array[4] == "*":  # DOM strict match if DOW="*"
            if input_day_of_the_month not in cron_day_of_the_month_arr:
                match = False

        if (input_day_of_the_week not in cron_day_of_the_week_arr and
            input_day_of_the_month not in cron_day_of_the_month_arr):
            match = False

        if input_month not in cron_month_arr:
            match = False

        return match

        
