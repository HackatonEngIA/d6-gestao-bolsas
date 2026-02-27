#!/usr/bin/env python3
import xml.etree.ElementTree as ET
import json
import re

def parse_shared_strings(path):
    """Parse shared strings from xlsx"""
    tree = ET.parse(path)
    root = tree.getroot()
    ns = {'main': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    strings = []
    for si in root.findall('.//main:si', ns):
        text = ''
        for t in si.findall('.//main:t', ns):
            if t.text:
                text += t.text
        strings.append(text)
    return strings

def parse_sheet(path, shared_strings):
    """Parse a sheet and return data"""
    tree = ET.parse(path)
    root = tree.getroot()
    ns = {'main': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    
    rows = []
    for row in root.findall('.//main:row', ns):
        row_num = row.get('r')
        cells = {}
        for cell in row.findall('main:c', ns):
            ref = cell.get('r')
            cell_type = cell.get('t')
            value_elem = cell.find('main:v', ns)
            
            if value_elem is not None and value_elem.text:
                if cell_type == 's':  # shared string
                    idx = int(value_elem.text)
                    cells[ref] = shared_strings[idx] if idx < len(shared_strings) else ''
                else:
                    cells[ref] = value_elem.text
            else:
                cells[ref] = ''
        rows.append({'row': row_num, 'cells': cells})
    
    return rows

def col_to_idx(col):
    """Convert column letter to index (A=0, B=1, etc)"""
    result = 0
    for c in col:
        result = result * 26 + (ord(c.upper()) - ord('A') + 1)
    return result - 1

def extract_cell_ref(ref):
    """Extract column and row from cell reference"""
    match = re.match(r'([A-Z]+)(\d+)', ref)
    if match:
        return match.group(1), int(match.group(2))
    return None, None

def rows_to_table(rows):
    """Convert rows to table format (list of dicts)"""
    if not rows:
        return []
    
    # Find header row (first non-empty)
    header_row = None
    for row in rows:
        if any(v for v in row['cells'].values()):
            header_row = row
            break
    
    if not header_row:
        return []
    
    # Get headers
    headers = []
    cols = []
    for ref, val in sorted(header_row['cells'].items(), key=lambda x: (extract_cell_ref(x[0])[1] or 0, col_to_idx(extract_cell_ref(x[0])[0] or 'A'))):
        col, _ = extract_cell_ref(ref)
        if col not in cols:
            cols.append(col)
            headers.append(val)
    
    # Get data rows
    table = []
    for row in rows:
        if row == header_row:
            continue
        if not any(v for v in row['cells'].values()):
            continue
        
        record = {}
        for ref, val in row['cells'].items():
            col, rownum = extract_cell_ref(ref)
            if col in cols:
                idx = cols.index(col)
                if idx < len(headers) and headers[idx]:
                    record[headers[idx]] = val
        
        if record:
            table.append(record)
    
    return table

# Main extraction
shared_strings = parse_shared_strings('xlsx_extract/xl/sharedStrings.xml')

sheets = {
    'Bolsistas': 'xlsx_extract/xl/worksheets/sheet1.xml',
    'Plano_de_Carreira': 'xlsx_extract/xl/worksheets/sheet2.xml',
    'Regras_Normativas': 'xlsx_extract/xl/worksheets/sheet3.xml',
    'Projetos': 'xlsx_extract/xl/worksheets/sheet4.xml',
    'Alocacoes': 'xlsx_extract/xl/worksheets/sheet5.xml',
}

data = {}
for name, path in sheets.items():
    rows = parse_sheet(path, shared_strings)
    table = rows_to_table(rows)
    data[name] = table
    print(f"\n=== {name} ({len(table)} registros) ===")
    for i, row in enumerate(table[:5]):
        print(row)
    if len(table) > 5:
        print(f"... e mais {len(table) - 5} registros")

# Save to JSON
with open('dados_iniciais.json', 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, indent=2)

print("\n\nDados salvos em dados_iniciais.json")
