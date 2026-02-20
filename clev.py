import csv
import collections
import re
from pathlib import Path


def extract_csv(csv_file_path: Path) -> tuple[list[dict[str, str]] | None, list[str] | None]:
    """
    Reads a CSV file and returns its contents as a list of dictionaries.
    Also returns the fieldnames (column headers) of the CSV.

    :param csv_file_path: Path to the CSV file
    :return: Tuple of (list of row dictionaries, list of fieldnames) or (None, None) on error
    """
    # Check if file exists
    if not csv_file_path.exists():
        print(f"\n  [ERROR] File '{csv_file_path}' not found")
        return None, None
    
    # Check if it's a CSV file
    if csv_file_path.suffix.lower() not in ['.csv', '.txt']:
        print(f"\n  [ERROR] File '{csv_file_path}' is not a CSV file")
        print(f"  File type detected: {csv_file_path.suffix}")
        print("  Please provide a .csv or .txt file")
        return None, None
    
    csv_list: list[dict[str, str]] = []
    fieldnames: list[str] = []

    try:
        with open(csv_file_path, 'r', encoding='utf-8') as csv_file:
            csv_reader_dict: csv.DictReader = csv.DictReader(csv_file)
            fieldnames = list(csv_reader_dict.fieldnames) if csv_reader_dict.fieldnames else []
            
            if not fieldnames:
                print("\n  [ERROR] CSV file has no headers")
                return None, None
            
            for row in csv_reader_dict:
                csv_list.append(dict(row))
                
    except UnicodeDecodeError:
        print(f"\n  [ERROR] File '{csv_file_path}' is not a text file or has incompatible encoding")
        print("  This might be a binary file (like .py, .exe, .jpg)")
        return None, None
    except csv.Error as e:
        print(f"\n  [ERROR] File is not properly formatted as CSV")
        print(f"  CSV Error: {e}")
        return None, None
    except Exception as e:
        print(f"\n  [ERROR] Error reading file: {e}")
        return None, None

    if not csv_list:
        print("\n  [!] Warning: CSV file is empty (no data rows)")
        return None, None

    return csv_list, fieldnames


def all_rows_length(csv_list: list[dict[str, str]]) -> list[int]:
    """
    Returns a list of integers representing the number of columns in each row.

    :param csv_list: List of dictionaries representing the CSV rows
    :return: List of integers representing the length of each row
    """
    all_lengths_rows: list[int] = []
    for csv_dict in csv_list:
        all_lengths_rows.append(len(csv_dict))
    return all_lengths_rows


def rows_statistic_mode(all_lengths_rows: list[int]) -> int:
    """
    Returns the most common row length in the CSV.
    This is used as the expected/standard row length for comparison.

    :param all_lengths_rows: List of integers representing the length of each row
    :return: The most common row length
    """
    most_common_result: list[tuple[int, int]] = collections.Counter(all_lengths_rows).most_common(1)
    statistic_mode: int = most_common_result[0][0]
    return statistic_mode


def check_rows_length(csv_list: list[dict[str, str]], rows_statistic_mode: int) -> dict[str, int | list[int]] | None:
    """
    Checks each row against the most common row length and reports inconsistencies.

    :param csv_list: List of dictionaries representing the CSV rows
    :param rows_statistic_mode: The most common row length (expected length)
    :return: Dictionary with issue count and affected rows, or None if no issues
    """
    issues_found: bool = False
    issue_count: int = 0
    max_display: int = 10
    affected_rows: list[int] = []

    for index_counter, csv_dict in enumerate(csv_list, start=1):
        if len(csv_dict) < rows_statistic_mode:
            if issue_count < max_display:
                print(f"  [!] Row {index_counter} has {rows_statistic_mode - len(csv_dict)} fewer columns than expected")
            issue_count += 1
            affected_rows.append(index_counter)
            issues_found = True
        elif len(csv_dict) > rows_statistic_mode:
            if issue_count < max_display:
                print(f"  [!] Row {index_counter} has {len(csv_dict) - rows_statistic_mode} more columns than expected")
            issue_count += 1
            affected_rows.append(index_counter)
            issues_found = True
    
    if issue_count > max_display:
        print(f"  ... and {issue_count - max_display} more rows with inconsistent length")

    if not issues_found:
        print("  [OK] All rows have consistent column counts")
        return None
    
    return {'count': issue_count, 'rows': affected_rows}


def check_header_duplicates(fieldnames: list[str]) -> dict[str, list[int]] | None:
    """
    Checks for duplicate column headers in the CSV (case-insensitive).
    Returns a dictionary of duplicate names and their column positions, or None if no duplicates.

    :param fieldnames: List of column header names
    :return: Dictionary mapping duplicate names to their column indices, or None if no duplicates
    """
    if not fieldnames:
        return None

    fieldnames_lowercase: list[str] = [key.lower() for key in fieldnames]
    field_names_count_lowercase: collections.Counter = collections.Counter(fieldnames_lowercase)

    duplicate_field_names_list: list[str] = []
    for k, v in field_names_count_lowercase.items():
        if v > 1:
            duplicate_field_names_list.append(k)

    if not duplicate_field_names_list:
        return None

    all_names_index: dict[str, list[int]] = {}
    for name in duplicate_field_names_list:
        name_index: list[int] = [i for i, v in enumerate(fieldnames_lowercase, start=1) if name == v]
        all_names_index[name] = name_index

    return all_names_index


def check_strippable(csv_list: list[dict[str, str]]) -> dict[str, dict[int, list[dict[str, str]]] | int] | None:
    """
    Checks for values with leading or trailing whitespace.
    Reports which rows and columns have strippable whitespace.
    
    :param csv_list: List of dictionaries representing the CSV rows
    :return: Dictionary containing strippable cell info and total count, or None if none found
    """
    strippable_cells: dict[int, list[dict[str, str]]] = {}
    total_strippable: int = 0
    
    for row_index, row in enumerate(csv_list, start=1):
        for column, value in row.items():
            if value != value.strip():
                if row_index not in strippable_cells:
                    strippable_cells[row_index] = []
                strippable_cells[row_index].append({
                    'column': column,
                    'original': value,
                    'stripped': value.strip()
                })
                total_strippable += 1
    
    if not strippable_cells:
        return None
    
    return {'cells': strippable_cells, 'total': total_strippable}


def check_row_duplicates(csv_list: list[dict[str, str]]) -> dict[int, list[int]] | None:
    """
    Checks for duplicate rows in the CSV.
    Reports which rows are duplicates of which original rows.

    :param csv_list: List of dictionaries representing the CSV rows
    :return: Dictionary mapping original row indices to lists of duplicate row indices, or None if no duplicates
    """
    rows_without_duplicate: dict[tuple, int] = {}
    rows_with_duplicates: dict[int, list[int]] = {}

    for index, row in enumerate(csv_list, start=1):
        key: tuple = tuple(sorted(row.items()))

        if key not in rows_without_duplicate:
            rows_without_duplicate[key] = index
        else:
            first_index: int = rows_without_duplicate[key]

            if first_index not in rows_with_duplicates:
                rows_with_duplicates[first_index] = []

            rows_with_duplicates[first_index].append(index)

    if not rows_with_duplicates:
        return None
    
    return rows_with_duplicates


def check_empty(csv_list: list[dict[str, str]]) -> dict[str, dict[int, list[str]] | int | dict[str, int]] | None:
    """
    Checks for empty cells in the CSV.
    Detects empty strings, whitespace-only values, and None values.
    
    :param csv_list: List of dictionaries representing the CSV rows
    :return: Dictionary with empty cell information or None if no empty cells
    """
    empty_cells: dict[int, list[str]] = {}
    total_empty: int = 0
    column_empty_counts: dict[str, int] = {}
    
    for row_index, row in enumerate(csv_list, start=1):
        for column, value in row.items():
            # Check if value is empty (empty string, whitespace only, or None)
            if value is None or value.strip() == '':
                if row_index not in empty_cells:
                    empty_cells[row_index] = []
                empty_cells[row_index].append(column)
                total_empty += 1
                
                # Count empties per column
                if column not in column_empty_counts:
                    column_empty_counts[column] = 0
                column_empty_counts[column] += 1
    
    if not empty_cells:
        return None
    
    return {
        'cells': empty_cells,
        'total': total_empty,
        'by_column': column_empty_counts
    }


def check_invalid_email(csv_list: list[dict[str, str]]) -> str | None:
    """
    Checks for invalid email addresses in a column named 'email' (case-insensitive).
    Reports each row's validity and returns a comma-separated string of invalid row indices.

    :param csv_list: List of dictionaries representing the CSV rows
    :return: Comma-separated string of row indices with invalid emails, or None if no email column
    """
    invalid_emails_list: list[int] = []
    email_pattern_regex: re.Pattern = re.compile(r"[a-zA-Z0-9]+\S*@\S*[a-zA-Z]")

    # Find email column (case-insensitive)
    email_column: str | None = None
    for key in csv_list[0].keys():
        if key.lower() == 'email':
            email_column = key
            break

    if email_column is None:
        print('  [i] No column named "email" found (checked case-insensitively)')
        return None

    print(f"\n  Validating emails in column '{email_column}'...")
    for row_index, csv_dict in enumerate(csv_list, start=1):
        value: str = csv_dict[email_column]
        
        # Skip empty emails
        if value.strip() == '':
            continue
        
        email_pattern_regex_check: re.Match | None = email_pattern_regex.fullmatch(value)
        if not email_pattern_regex_check:
            print(f"    [!] Row {row_index}: Invalid email '{value}'")
            invalid_emails_list.append(row_index)

    if invalid_emails_list:
        invalid_emails_str: str = ", ".join(map(str, invalid_emails_list))
        print(f"\n  Total invalid emails: {len(invalid_emails_list)}")
        return invalid_emails_str
    else:
        print("  [OK] All emails are valid")
        return None


def detect_column_type(csv_list: list[dict[str, str]], column_name: str) -> dict[str, str | dict[str, int] | dict[str, list[str]] | int]:
    """
    Detects the data type of a column by analyzing all values.
    Returns detailed type information including counts and examples.
    
    :param csv_list: List of dictionaries representing the CSV rows
    :param column_name: Name of the column to analyze
    :return: Dictionary with type information
    """
    # Check if column exists (case-insensitive)
    actual_column_name: str | None = None
    for col in csv_list[0].keys():
        if col.lower() == column_name.lower():
            actual_column_name = col
            break
    
    if actual_column_name is None:
        return {'type': 'not_found', 'message': f"Column '{column_name}' not found"}
    
    counts: dict[str, int] = {
        'numeric': 0,
        'empty': 0,
        'text': 0,
        'date': 0,
        'currency': 0
    }
    
    examples: dict[str, list[str]] = {
        'text': [],
        'currency': [],
        'date': []
    }
    
    # Date patterns to check
    date_patterns: list[str] = [
        r'\d{4}-\d{2}-\d{2}',  # YYYY-MM-DD
        r'\d{2}/\d{2}/\d{4}',  # DD/MM/YYYY or MM/DD/YYYY
        r'\d{2}-\d{2}-\d{4}',  # DD-MM-YYYY
    ]
    
    for row_index, row in enumerate(csv_list, start=1):
        value: str = row[actual_column_name]
        
        # Check if empty
        if value is None or value.strip() == '':
            counts['empty'] += 1
            continue
        
        # Try numeric (int or float)
        try:
            float(value)
            counts['numeric'] += 1
            continue
        except ValueError:
            pass
        
        # Check for currency format ($ £ € with optional commas)
        if re.match(r'^[$£€]\s*[\d,]+\.?\d*$', value):
            counts['currency'] += 1
            if len(examples['currency']) < 3:
                examples['currency'].append(f"{value} (row {row_index})")
            continue
        
        # Check for date patterns
        is_date: bool = False
        for pattern in date_patterns:
            if re.match(pattern, value):
                counts['date'] += 1
                is_date = True
                if len(examples['date']) < 3:
                    examples['date'].append(f"{value} (row {row_index})")
                break
        
        if is_date:
            continue
        
        # If none of the above, it's text
        counts['text'] += 1
        if len(examples['text']) < 3:
            examples['text'].append(f"'{value}' (row {row_index})")
    
    # Determine overall type
    total_values: int = len(csv_list)
    non_empty: int = total_values - counts['empty']
    
    column_type: str
    if non_empty == 0:
        column_type = 'all_empty'
    elif counts['numeric'] == non_empty:
        column_type = 'numeric'
    elif counts['numeric'] + counts['empty'] == total_values:
        column_type = 'numeric_with_empty'
    elif counts['currency'] == non_empty:
        column_type = 'currency'
    elif counts['currency'] + counts['empty'] == total_values:
        column_type = 'currency_with_empty'
    elif counts['date'] == non_empty:
        column_type = 'date'
    elif counts['text'] == non_empty:
        column_type = 'text'
    else:
        column_type = 'mixed'
    
    return {
        'type': column_type,
        'counts': counts,
        'examples': examples,
        'total': total_values,
        'column_name': actual_column_name
    }


def strip_clean_all(csv_list: list[dict[str, str]]) -> int:
    """
    Strips leading and trailing whitespace from all values in all rows.
    Shows preview and asks for confirmation before modifying.
    
    :param csv_list: List of dictionaries representing the CSV rows
    :return: Count of values that were stripped, or 0 if cancelled
    """
    # First, check what would be stripped
    preview_info = check_strippable(csv_list)
    
    if preview_info is None:
        print("\n  [i] No whitespace to strip")
        return 0
    
    print(f"\n  Preview: {preview_info['total']} values will be stripped")
    
    # Show first few examples
    displayed: int = 0
    max_preview: int = 5
    
    for row_num, cells in preview_info['cells'].items():
        if displayed >= max_preview:
            remaining: int = preview_info['total'] - max_preview
            print(f"    ... and {remaining} more")
            break
        for cell in cells:
            print(f"    Row {row_num}, '{cell['column']}': '{cell['original']}' -> '{cell['stripped']}'")
            displayed += 1
            if displayed >= max_preview:
                break
    
    confirm: str = input("\n  Proceed with stripping? (y/n): ").strip().lower()
    
    if confirm != 'y':
        print("  Cancelled")
        return 0
    
    # Actually strip
    stripped_count: int = 0
    for row in csv_list:
        for key in row:
            original: str = row[key]
            stripped: str = original.strip()
            if original != stripped:
                row[key] = stripped
                stripped_count += 1
    
    return stripped_count


def fill_empty(csv_list: list[dict[str, str]]) -> int:
    """
    Fills empty cells in the CSV based on user choice.
    User can fill all with same value or different values per column.
    Includes back option to return to menu.
    
    :param csv_list: List of dictionaries representing the CSV rows
    :return: Count of cells filled
    """
    # First check what's empty
    empty_info: dict | None = check_empty(csv_list)
    
    if empty_info is None:
        print("\n  [i] No empty cells found")
        return 0
    
    # Show detailed empty cell information
    print(f"\n  Found {empty_info['total']} empty cells:")
    
    displayed_rows: int = 0
    max_display_rows: int = 10
    
    for row_num, columns in empty_info['cells'].items():
        if displayed_rows < max_display_rows:
            if len(columns) == 1:
                print(f"    [!] Row {row_num}, column '{columns[0]}': empty")
            else:
                column_list: str = "', '".join(columns)
                print(f"    [!] Row {row_num}, columns '{column_list}': empty")
            displayed_rows += 1
        else:
            remaining_rows: int = len(empty_info['cells']) - max_display_rows
            print(f"    ... and {remaining_rows} more rows with empty cells")
            break
    
    print(f"\n  Summary by column:")
    for col, count in empty_info['by_column'].items():
        print(f"    [!] {col}: {count} empty")
    
    # MAIN MENU LOOP
    while True:
        print("\nHow would you like to fill them?")
        print("1. Fill ALL with same value")
        print("2. Fill by column (different value per column)")
        print("3. Cancel")
        
        choice: str = input("\nChoice: ").strip()
        
        if choice == "1":
            # INNER LOOP for fill value
            while True:
                fill_value: str = input("Enter value to fill all empty cells (or 'b' to go back): ").strip()
                
                if fill_value.lower() == 'b':
                    break  # Go back to main menu
                
                if not fill_value:
                    print("  [!] Please enter a value")
                    continue
                
                # Confirm
                confirm: str = input(f"Fill {empty_info['total']} cells with '{fill_value}'? (y/n): ").strip().lower()
                
                if confirm == 'y':
                    # Actually fill
                    filled_count: int = 0
                    for row in csv_list:
                        for key, value in row.items():
                            if value is None or value.strip() == '':
                                row[key] = fill_value
                                filled_count += 1
                    
                    print(f"\n  [OK] Filled {filled_count} cells with '{fill_value}'")
                    return filled_count
                else:
                    print("  Cancelled")
                    break  # Go back to main menu
            
            # Continue outer loop (show menu again)
            continue
        
        elif choice == "2":
            # Fill by column
            column_fill_values: dict[str, str] = {}
            cancelled: bool = False
            
            for column in empty_info['by_column']:
                while True:
                    fill_value = input(f"\nColumn '{column}' has {empty_info['by_column'][column]} empty cells.\nFill with (or 'b' to go back): ").strip()
                    
                    if fill_value.lower() == 'b':
                        cancelled = True
                        break
                    
                    if not fill_value:
                        print("  [!] Please enter a value")
                        continue
                    
                    column_fill_values[column] = fill_value
                    break
                
                if cancelled:
                    break
            
            if cancelled:
                print("  Cancelled")
                continue  # Show main menu again
            
            # Confirm
            print(f"\nAbout to fill {empty_info['total']} cells with different values per column.")
            confirm = input("Proceed? (y/n): ").strip().lower()
            
            if confirm == 'y':
                # Actually fill
                filled_count = 0
                for row in csv_list:
                    for key, value in row.items():
                        if (value is None or value.strip() == '') and key in column_fill_values:
                            row[key] = column_fill_values[key]
                            filled_count += 1
                
                print(f"\n  [OK] Filled {filled_count} cells")
                return filled_count
            else:
                print("  Cancelled")
                continue  # Show main menu again
        
        elif choice == "3":
            print("\n  Cancelled")
            return 0
        
        else:
            print("  [!] Invalid choice. Enter 1, 2, or 3")
            continue


def remove_duplicates(csv_list: list[dict[str, str]]) -> tuple[list[dict[str, str]], int]:
    """
    Removes duplicate rows from the CSV.
    Shows preview and asks for confirmation before removing.
    Keeps the first occurrence of each unique row.
    
    :param csv_list: List of dictionaries representing the CSV rows
    :return: Tuple of (new csv_list with duplicates removed, count of removed rows)
    """
    # First check what duplicates exist
    duplicate_info = check_row_duplicates(csv_list)
    
    if duplicate_info is None:
        print("\n  [i] No duplicate rows found")
        return csv_list, 0
    
    # Show preview
    total_duplicates: int = sum(len(dups) for dups in duplicate_info.values())
    print(f"\n  Preview: {total_duplicates} duplicate rows will be removed")
    
    displayed: int = 0
    max_display: int = 5
    
    for first_row, duplicates in duplicate_info.items():
        if displayed >= max_display:
            remaining: int = len(duplicate_info) - max_display
            print(f"    ... and {remaining} more duplicate groups")
            break
        print(f"    [!] Row {first_row} has duplicates at rows: {', '.join(map(str, duplicates))}")
        displayed += 1
    
    confirm: str = input(f"\n  Remove {total_duplicates} duplicate rows? (y/n): ").strip().lower()
    
    if confirm != 'y':
        print("  Cancelled")
        return csv_list, 0
    
    # Actually remove duplicates
    seen: set = set()
    unique_rows: list[dict[str, str]] = []
    removed_count: int = 0
    
    for row in csv_list:
        row_tuple: tuple = tuple(sorted(row.items()))
        
        if row_tuple not in seen:
            seen.add(row_tuple)
            unique_rows.append(row)
        else:
            removed_count += 1
    
    return unique_rows, removed_count


def avg(csv_list: list[dict[str, str]], header_name: str) -> float | None:
    """
    Calculates the average of a numeric column.
    Handles empty cells, currency formats, and validates data types.
    
    :param csv_list: List of dictionaries representing the CSV rows
    :param header_name: Name of the column to average
    :return: Average value or None if cannot calculate
    """
    # Detect column type
    type_info: dict = detect_column_type(csv_list, header_name)
    
    # Handle not found
    if type_info['type'] == 'not_found':
        print(f"\n  [ERROR] {type_info['message']}")
        return None
    
    # Use the actual column name (case-corrected)
    actual_column: str = type_info['column_name']
    
    # Handle all empty
    if type_info['type'] == 'all_empty':
        print(f"\n  [ERROR] Column '{actual_column}' is completely empty")
        return None
    
    # Handle text column
    if type_info['type'] == 'text':
        print(f"\n  [ERROR] Cannot average column '{actual_column}'")
        print(f"  Reason: Column contains text values")
        print(f"  Examples: {', '.join(type_info['examples']['text'][:3])}")
        return None
    
    # Handle date column
    if type_info['type'] == 'date':
        print(f"\n  [ERROR] Cannot average column '{actual_column}'")
        print(f"  Reason: Column contains date values")
        print(f"\n  For date columns, you can:")
        print(f"    -> Find earliest date")
        print(f"    -> Find latest date")
        print(f"    -> Find date range")
        return None
    
    # Handle mixed column
    if type_info['type'] == 'mixed':
        print(f"\n  [ERROR] Cannot average column '{actual_column}'")
        print(f"  Reason: Column contains mixed data types")
        print(f"\n  Found:")
        if type_info['counts']['numeric'] > 0:
            print(f"    [!] {type_info['counts']['numeric']} numeric values")
        if type_info['counts']['text'] > 0:
            print(f"    [!] {type_info['counts']['text']} text values: {', '.join(type_info['examples']['text'][:3])}")
        if type_info['counts']['date'] > 0:
            print(f"    [!] {type_info['counts']['date']} date values: {', '.join(type_info['examples']['date'][:3])}")
        if type_info['counts']['empty'] > 0:
            print(f"    [!] {type_info['counts']['empty']} empty cells")
        print(f"\n  Please clean the data first, then try again.")
        return None
    
    # Handle numeric or currency column
    if type_info['type'] in ['numeric', 'numeric_with_empty', 'currency', 'currency_with_empty']:
        
        # If there are empty cells, ask user what to do
        skip_empty: bool = True
        if type_info['counts']['empty'] > 0:
            print(f"\n  [i] Column '{actual_column}' contains {type_info['counts']['empty']} empty cells")
            print(f"\nHow should empty cells be handled?")
            print(f"1. Skip empty cells (average {type_info['counts']['numeric'] + type_info['counts']['currency']} values only)")
            print(f"2. Replace empty with 0 (average {type_info['total']} values)")
            print(f"3. Cancel")
            
            choice: str = input("\nChoice: ").strip()
            
            if choice == "3":
                print("\n  Cancelled")
                return None
            
            skip_empty = (choice == "1")
        
        # If currency, inform user
        is_currency: bool = type_info['type'] in ['currency', 'currency_with_empty']
        if is_currency:
            print(f"\n  [i] Detected currency format")
            print(f"  Examples: {', '.join(type_info['examples']['currency'][:3])}")
            print(f"  Stripping currency symbols and commas...")
        
        # Calculate average
        total: float = 0
        count: int = 0
        
        for row in csv_list:
            value: str = row[actual_column]
            
            # Handle empty
            if value is None or value.strip() == '':
                if skip_empty:
                    continue
                else:
                    value = "0"
            
            # Strip currency symbols if needed
            if is_currency:
                value = re.sub(r'[$£€,\s]', '', value)
            
            # Convert and add
            try:
                total += float(value)
                count += 1
            except ValueError:
                continue
        
        if count == 0:
            print("\n  [ERROR] No values to average")
            return None
        
        average: float = total / count
        
        # Display result
        print(f"\n  [OK] Average of column '{actual_column}': ", end='')
        if is_currency:
            print(f"${average:,.2f}")
        else:
            print(f"{average:.2f}")
        
        if skip_empty and type_info['counts']['empty'] > 0:
            print(f"  (Calculated from {count} values, {type_info['counts']['empty']} empty cells skipped)")
        
        return average
    
    return None


def display_rows(csv_list: list[dict[str, str]], rows_range: int) -> None:
    """
    Displays the first N rows of the CSV data.

    :param csv_list: List of dictionaries representing the CSV rows
    :param rows_range: Number of rows to display
    """
    print(f"\nDisplaying {min(rows_range, len(csv_list))} rows:\n")
    for index, csv_rows in enumerate(csv_list[:rows_range], start=1):
        print(f"Row {index}:")
        for key, value in csv_rows.items():
            print(f"  {key}: {value}")
        print()


def save_csv(csv_list: list[dict[str, str]], fieldnames: list[str], output_path: str | Path | None = None) -> bool:
    """
    Saves the CSV data to a new file.
    Includes retry logic for invalid paths and error handling.
    
    :param csv_list: List of dictionaries representing the CSV rows
    :param fieldnames: List of column headers
    :param output_path: Path to save the file (optional, will prompt if not provided)
    :return: True if successful
    """
    while True:  # Loop until success or user quits
        if output_path is None:
            user_input: str = input("\nEnter output file path (or 'q' to cancel): ").strip()
            
            if user_input.lower() == 'q':
                print("  Cancelled")
                return False
            
            output_path = user_input
        
        try:
            output_path_obj: Path = Path(output_path)
            
            # Check if parent directory exists
            if not output_path_obj.parent.exists():
                print(f"  [ERROR] Directory '{output_path_obj.parent}' does not exist")
                output_path = None
                continue
            
            # Check if file already exists
            if output_path_obj.exists():
                overwrite: str = input(f"  [!] File '{output_path}' already exists. Overwrite? (y/n): ").strip().lower()
                if overwrite != 'y':
                    output_path = None
                    continue
            
            # Try to save
            with open(output_path_obj, 'w', newline='', encoding='utf-8') as file:
                writer: csv.DictWriter = csv.DictWriter(file, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(csv_list)
            
            print(f"\n  [OK] File saved successfully: {output_path_obj}")
            return True
            
        except PermissionError:
            print(f"  [ERROR] Permission denied. File may be open in another program.")
            retry: str = input("  Try a different path? (y/n): ").strip().lower()
            if retry != 'y':
                return False
            output_path = None
            
        except Exception as e:
            print(f"  [ERROR] Error saving file: {e}")
            retry = input("  Try again? (y/n): ").strip().lower()
            if retry != 'y':
                return False
            output_path = None


def display_detailed_issues(issues: dict, csv_list: list[dict[str, str]], fieldnames: list[str], rows_mode: int) -> None:
    """
    Display detailed breakdown of all issues found during analysis.
    
    :param issues: Dictionary containing all detected issues
    :param csv_list: List of dictionaries representing the CSV rows
    :param fieldnames: List of column headers
    :param rows_mode: Expected number of columns per row
    """
    if issues['header_duplicates']:
        print("\n" + "-" * 60)
        print("HEADER DUPLICATES - DETAILS")
        print("-" * 60)
        print("  [!] WARNING: Duplicate column headers found!")
        print("  This may cause data loss. CSV DictReader uses the LAST occurrence.")
        for k, v in issues['header_duplicates'].items():
            print(f"    '{k}' appears at columns {v}")
        print("\n  Recommendation: Rename duplicate columns before processing")
    
    if issues['row_length']:
        print("\n" + "-" * 60)
        print("ROW LENGTH ISSUES - DETAILS")
        print("-" * 60)
        print(f"  Expected columns per row: {rows_mode}")
        check_rows_length(csv_list, rows_mode)
    
    if issues['strippable']:
        print("\n" + "-" * 60)
        print("WHITESPACE - DETAILS")
        print("-" * 60)
        print(f"  [!] {issues['strippable']['total']} values contain leading/trailing whitespace")
        count: int = 0
        for row_num, cells in issues['strippable']['cells'].items():
            if count >= 3:
                print(f"  ... and {issues['strippable']['total'] - 3} more")
                break
            for cell in cells:
                print(f"    Row {row_num}, column '{cell['column']}': '{cell['original']}' -> '{cell['stripped']}'")
                count += 1
    
    if issues['duplicates']:
        print("\n" + "-" * 60)
        print("DUPLICATE ROWS - DETAILS")
        print("-" * 60)
        count = 0
        for first_row, duplicates in issues['duplicates'].items():
            if count >= 5:
                print(f"  ... and {len(issues['duplicates']) - 5} more duplicate groups")
                break
            print(f"  [!] Row {first_row} has duplicates at rows: {', '.join(map(str, duplicates))}")
            count += 1
    
    if issues['empty']:
        print("\n" + "-" * 60)
        print("EMPTY CELLS - DETAILS")
        print("-" * 60)
        print(f"  [!] {issues['empty']['total']} empty cells found:")
        
        count = 0
        for row_num, columns in issues['empty']['cells'].items():
            if count >= 10:
                print(f"  ... and {len(issues['empty']['cells']) - 10} more rows with empty cells")
                break
            if len(columns) == 1:
                print(f"    [!] Row {row_num}, column '{columns[0]}': empty")
            else:
                column_list: str = "', '".join(columns)
                print(f"    [!] Row {row_num}, columns '{column_list}': empty")
            count += 1
        
        print(f"\n  Summary by column:")
        for col, count_val in issues['empty']['by_column'].items():
            print(f"    [!] {col}: {count_val} empty")


def main() -> None:
    """
    Main function that orchestrates the CSV processing workflow.
    Runs automatic analysis, then presents interactive menu for user actions.
    """
    print("=" * 60)
    print("Clev : CSV DATA PROCESSOR")
    print("=" * 60)
    
    # FILE INPUT LOOP - Keep asking until valid file or user quits
    csv_list = None
    fieldnames = None
    
    while True:
        print("\nEnter CSV file path (or type 'quit' to exit)")
        user_input: str = input("Path: ").strip()
        
        # Check if user wants to quit
        if user_input.lower() in ['quit', 'exit', 'q']:
            print("\nGoodbye!")
            return
        
        csv_file_path: Path = Path(user_input)
        
        print("\nParsing CSV file...")
        csv_list, fieldnames = extract_csv(csv_file_path)
        
        if csv_list is not None and fieldnames is not None:
            # Success! File loaded
            print(f"[OK] Successfully loaded {len(csv_list)} rows with {len(fieldnames)} columns\n")
            break
        
        # Failed to load - ask if user wants to retry
        print("\nFailed to load CSV file.")
        retry: str = input("Try again? (y/n): ").strip().lower()
        
        if retry != 'y':
            print("\nExiting program.")
            return

    # PHASE 1: COLLECT ALL ISSUES
    print("=" * 60)
    print("ANALYZING CSV FILE...")
    print("=" * 60)
    
    issues: dict = {}
    
    # Header check
    issues['header_duplicates'] = check_header_duplicates(fieldnames)
    
    # Row length check
    all_rows_length_variable: list[int] = all_rows_length(csv_list)
    rows_statistic_mode_variable: int = rows_statistic_mode(all_rows_length_variable)
    issues['row_length'] = None  # Will be populated if issues found
    
    # Whitespace check
    issues['strippable'] = check_strippable(csv_list)
    
    # Duplicate rows check
    issues['duplicates'] = check_row_duplicates(csv_list)
    
    # Empty cells check
    issues['empty'] = check_empty(csv_list)

    # PHASE 2: DISPLAY SUMMARY
    print("\n" + "=" * 60)
    print("ANALYSIS COMPLETE")
    print("=" * 60)
    
    # Count issues
    issue_count: int = 0
    clean_checks: list[str] = []
    
    if issues['header_duplicates']:
        issue_count += 1
    else:
        clean_checks.append("Header duplicates")
    
    # Check row lengths and collect info
    temp_check = check_rows_length(csv_list, rows_statistic_mode_variable)
    if temp_check:
        issues['row_length'] = temp_check
        issue_count += 1
    else:
        clean_checks.append("Row lengths")
    
    if issues['strippable']:
        issue_count += 1
    else:
        clean_checks.append("Whitespace")
    
    if issues['duplicates']:
        issue_count += 1
    else:
        clean_checks.append("Duplicate rows")
    
    if issues['empty']:
        issue_count += 1
    else:
        clean_checks.append("Empty cells")
    
    # Show summary
    if issue_count == 0:
        print("\n[OK] No issues found! Your CSV is clean.\n")
    else:
        print(f"\n[!] Found {issue_count} types of issues:\n")
        
        if issues['header_duplicates']:
            print("  [!] Duplicate column headers detected")
        
        if issues['row_length']:
            print(f"  [!] Row length: {issues['row_length']['count']} rows affected")
        
        if issues['strippable']:
            print(f"  [!] Whitespace: {issues['strippable']['total']} values affected")
        
        if issues['duplicates']:
            dup_count: int = sum(len(d) for d in issues['duplicates'].values())
            print(f"  [!] Duplicate rows: {dup_count} duplicates found")
        
        if issues['empty']:
            print(f"  [!] Empty cells: {issues['empty']['total']} cells found")
        
        if clean_checks:
            print(f"\n[OK] No issues: {', '.join(clean_checks)}")
        
        print("\n" + "-" * 60)
        view_details: str = input("View detailed report? (y/n): ").strip().lower()
        
        if view_details == 'y':
            display_detailed_issues(issues, csv_list, fieldnames, rows_statistic_mode_variable)

    # PHASE 3: USER MENU
    while True:
        print("\n\n\n\n\n\n" + "=" * 60)
        print("WHAT WOULD YOU LIKE TO DO?")
        print("=" * 60)
        print("1. Display rows")
        print("2. Strip whitespace from data")
        print("3. Fill empty cells")
        print("4. Remove duplicate rows")
        print("5. Check for invalid emails")
        print("6. Perform average on column")
        print("7. Save processed file")
        print("8. Exit")

        to_do: str = input("\nEnter choice (1-8): ").strip()

        if to_do == "1":
            print(f"\nTotal rows available: {len(csv_list)}")
            while True:
                try:
                    display_no: int = int(input("Enter number of rows to display: "))
                    if display_no <= 0:
                        print("Enter a number greater than 0")
                        continue
                    if display_no > len(csv_list):
                        print(f"Only {len(csv_list)} rows available. Showing all rows.")
                        display_no = len(csv_list)
                    break
                except ValueError:
                    print("Enter numbers only")
            display_rows(csv_list, display_no)

        elif to_do == "2":
            print("\n" + "-" * 60)
            print("STRIP WHITESPACE")
            print("-" * 60)
            stripped: int = strip_clean_all(csv_list)
            if stripped > 0:
                print(f"  [OK] Stripped whitespace from {stripped} values")

        elif to_do == "3":
            print("\n" + "-" * 60)
            print("FILL EMPTY CELLS")
            print("-" * 60)
            fill_empty(csv_list)

        elif to_do == "4":
            print("\n" + "-" * 60)
            print("REMOVE DUPLICATES")
            print("-" * 60)
            csv_list, removed = remove_duplicates(csv_list)
            if removed > 0:
                print(f"  [OK] Removed {removed} duplicate rows")
                print(f"  Remaining rows: {len(csv_list)}")

        elif to_do == "5":
            print("\n" + "-" * 60)
            print("EMAIL VALIDATION")
            print("-" * 60)
            check_invalid_email(csv_list)

        elif to_do == "6":
            print("\n" + "-" * 60)
            print("COLUMN AVERAGE")
            print("-" * 60)
            print(f"Available columns: {', '.join(fieldnames)}")
            header_name: str = input("\nEnter column name to average: ").strip()
            avg(csv_list, header_name)

        elif to_do == "7":
            print("\n" + "-" * 60)
            print("SAVE FILE")
            print("-" * 60)
            save_csv(csv_list, fieldnames)

        elif to_do == "8":
            print("\n" + "=" * 60)
            print("Thank you for using Clev!")
            print("=" * 60)
            break

        else:
            print("Invalid choice. Enter a number between 1-8")


if __name__ == "__main__":
    main()