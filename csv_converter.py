#!/usr/bin/env python3
"""
Babelish-compatible CSV converter with exact CLI interface matching the original Ruby library.
Supports separate subcommands: csv2android, csv2xcstrings, csv2strings
"""

import csv
import json
import os
import argparse
import re
from typing import Dict, List, Tuple, Optional


# CLDR plural categories by language
PLURAL_RULES = {
    'en': ['one', 'other'],
    'es': ['one', 'other'],
    'fr': ['one', 'other'],
    'de': ['one', 'other'],
    'it': ['one', 'other'],
    'pt': ['one', 'other'],
    'nl': ['one', 'other'],
    'sv': ['one', 'other'],
    'no': ['one', 'other'],
    'da': ['one', 'other'],
    'ru': ['one', 'few', 'many', 'other'],
    'pl': ['one', 'few', 'many', 'other'],
    'cs': ['one', 'few', 'many', 'other'],
    'sk': ['one', 'few', 'many', 'other'],
    'uk': ['one', 'few', 'many', 'other'],
    'ar': ['zero', 'one', 'two', 'few', 'many', 'other'],
    'he': ['one', 'two', 'many', 'other'],
    'zh': ['other'],
    'ja': ['other'],
    'ko': ['other'],
    'th': ['other'],
    'vi': ['other'],
    'id': ['other'],
    'ms': ['other'],
    'tr': ['one', 'other'],
    'hi': ['one', 'other'],
    'bn': ['one', 'other'],
    'ta': ['one', 'other'],
    'el': ['one', 'other'],
    'fi': ['one', 'other'],
    'hu': ['one', 'other'],
    'ro': ['one', 'few', 'other'],
}


class BabelishConverter:
    def __init__(self, filename: str, langs: Dict[str, str], 
                 csv_separator: str = ',', keys_column: int = 0,
                 comments_column: Optional[int] = None, state_column: Optional[int] = None,
                 excluded_states: List[str] = None, output_dir: str = './',
                 plurals_support: bool = False, default_lang: Optional[str] = None,
                 stripping: bool = False, output_basename: str = 'Localizable'):
        self.filename = filename
        self.langs = langs
        self.csv_separator = csv_separator
        self.keys_column = keys_column
        self.comments_column = comments_column
        self.state_column = state_column
        self.excluded_states = excluded_states or []
        self.output_dir = output_dir
        self.plurals_support = plurals_support
        self.default_lang = default_lang
        self.stripping = stripping
        self.output_basename = output_basename
        
        self.data = []
        self.headers = []
        
    def parse_csv(self) -> Tuple[List[Dict], List[str]]:
        """Parse CSV file with Babelish-compatible behavior"""
        with open(self.filename, 'r', encoding='utf-8') as file:
            reader = csv.reader(file, delimiter=self.csv_separator)
            rows = list(reader)
            
        if not rows:
            raise ValueError("CSV file is empty")
            
        self.headers = rows[0]
        
        # Validate column positions
        max_col = len(self.headers) - 1
        if self.keys_column > max_col:
            raise ValueError(f"Keys column {self.keys_column} exceeds available columns (0-{max_col})")
        if self.comments_column is not None and self.comments_column > max_col:
            raise ValueError(f"Comments column {self.comments_column} exceeds available columns (0-{max_col})")
        if self.state_column is not None and self.state_column > max_col:
            raise ValueError(f"State column {self.state_column} exceeds available columns (0-{max_col})")
        
        # Convert rows to dictionaries
        for row in rows[1:]:
            if len(row) != len(self.headers):
                continue  # Skip malformed rows
                
            # Apply state filtering
            if self.state_column is not None:
                state_value = row[self.state_column] if self.state_column < len(row) else ''
                if state_value and state_value in self.excluded_states:
                    continue
            
            # Skip empty key rows
            key_value = row[self.keys_column] if self.keys_column < len(row) else ''
            if not key_value or not key_value.strip():
                continue
                
            row_dict = {}
            for i, header in enumerate(self.headers):
                value = row[i] if i < len(row) else ''
                
                # Apply stripping if enabled
                if self.stripping and value:
                    value = value.strip()
                
                # Apply default language fallback if value is empty
                if not value and self.default_lang and header in self.langs:
                    default_value = row[self.headers.index(self.default_lang)] if self.default_lang in self.headers else ''
                    if default_value:
                        value = default_value
                
                row_dict[header] = value
            
            self.data.append(row_dict)
        
        return self.data, self.headers
        
    def detect_plurals(self) -> Tuple[Dict[str, Dict[str, Dict]], List[Dict]]:
        """Detect plural patterns in CSV data"""
        if not self.plurals_support:
            return {}, self.data
            
        plurals = {}
        regular_strings = []
        
        key_header = self.headers[self.keys_column]
        
        for row in self.data:
            key = row[key_header]
            if '.' in key and key.split('.')[-1] in ['zero', 'one', 'two', 'few', 'many', 'other']:
                # This is a plural key
                base_key, quantity = key.rsplit('.', 1)
                if base_key not in plurals:
                    plurals[base_key] = {}
                plurals[base_key][quantity] = row
            else:
                regular_strings.append(row)
        
        return plurals, regular_strings
        
    def get_comment(self, row: Dict) -> str:
        """Extract comment from row"""
        if self.comments_column is not None:
            comment_header = self.headers[self.comments_column]
            return row.get(comment_header, '').strip()
        return ''
        
    def contains_complex_content(self, text: str) -> bool:
        """Check if text contains HTML, XML, or special characters requiring CDATA"""
        if not text:
            return False
        
        html_patterns = [
            r'<[^>]+>',          # HTML/XML tags
            r'&[a-zA-Z]+;',      # HTML entities
            r'[<>&"\']',         # Special XML characters
        ]
        
        return any(re.search(pattern, text) for pattern in html_patterns)
        
    def escape_for_android(self, text: str, force_cdata: bool = False) -> str:
        """Escape text for Android XML with smart CDATA detection"""
        if not text:
            return text
            
        needs_cdata = force_cdata or self.contains_complex_content(text)
        
        if needs_cdata:
            # Use CDATA for complex content, escape CDATA end sequences
            cdata_content = text.replace(']]>', ']]]]><![CDATA[>')
            return f'<![CDATA[{cdata_content}]]>'
        else:
            # Simple escaping for basic content
            return (text.replace('&', '&amp;')
                       .replace('<', '&lt;')
                       .replace('>', '&gt;')
                       .replace('"', '\\"')
                       .replace("'", "\\'"))


def csv2android(args):
    """Convert CSV to Android XML files (matches Babelish csv2android)"""
    converter = BabelishConverter(
        filename=args.filename,
        langs=args.langs,
        csv_separator=args.csv_separator,
        keys_column=args.keys_column,
        comments_column=args.comments_column,
        state_column=args.state_column,
        excluded_states=args.excluded_states,
        output_dir=args.output_dir,
        plurals_support=args.plurals_support,
        default_lang=getattr(args, 'default_lang', None),
        stripping=getattr(args, 'stripping', False),
        output_basename=getattr(args, 'output_basename', 'strings')
    )
    
    converter.parse_csv()
    plurals, regular_strings = converter.detect_plurals()
    
    key_header = converter.headers[converter.keys_column]
    created_files = []
    
    for lang_name, lang_code in converter.langs.items():
        # Create values directory
        values_dir = f"values-{lang_code}" if lang_code != 'en' else "values"
        full_dir = os.path.join(converter.output_dir, values_dir)
        os.makedirs(full_dir, exist_ok=True)
        
        # Generate XML content
        xml_lines = ['<?xml version="1.0" encoding="utf-8"?>', '<resources>']
        
        # Add regular strings
        for row in regular_strings:
            key = row[key_header]
            value = row.get(lang_name, '')
            comment = converter.get_comment(row)
            
            if comment:
                xml_lines.append(f'\t<!-- {comment} -->')
            
            if converter.contains_complex_content(value):
                escaped_value = converter.escape_for_android(value, force_cdata=True)
                xml_lines.append(f'\t<string name="{key}" formatted="true">{escaped_value}</string>')
            else:
                escaped_value = converter.escape_for_android(value)
                xml_lines.append(f'\t<string name="{key}">{escaped_value}</string>')
        
        # Add plurals
        for base_key, quantities in plurals.items():
            comment = next((converter.get_comment(row) for row in quantities.values() if converter.get_comment(row)), '')
            
            xml_lines.append(f'\t<plurals name="{base_key}">')
            if comment:
                xml_lines.append(f'\t\t<!-- {comment} -->')
            
            # Sort quantities by CLDR order
            lang_plural_rules = PLURAL_RULES.get(lang_code, ['other'])
            sorted_quantities = []
            for quantity in lang_plural_rules:
                if quantity in quantities:
                    sorted_quantities.append(quantity)
            # Add any remaining quantities not in the standard order
            for quantity in quantities:
                if quantity not in sorted_quantities:
                    sorted_quantities.append(quantity)
            
            for quantity in sorted_quantities:
                if quantity in quantities:
                    row = quantities[quantity]
                    value = row.get(lang_name, '')
                    escaped_value = converter.escape_for_android(value)
                    xml_lines.append(f'\t\t<item quantity="{quantity}">{escaped_value}</item>')
            
            xml_lines.append('\t</plurals>')
        
        xml_lines.append('</resources>')
        
        # Write file
        output_file = os.path.join(full_dir, f'{converter.output_basename}.xml')
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write('\n'.join(xml_lines))
        
        created_files.append(output_file)
        print(f"Created: {output_file}")
    
    return created_files


def csv2xcstrings(args):
    """Convert CSV to iOS String Catalog (matches Babelish csv2xcstrings)"""
    converter = BabelishConverter(
        filename=args.filename,
        langs=args.langs,
        csv_separator=args.csv_separator,
        keys_column=args.keys_column,
        comments_column=args.comments_column,
        state_column=args.state_column,
        excluded_states=args.excluded_states,
        output_dir=args.output_dir,
        plurals_support=args.plurals_support,
        default_lang=getattr(args, 'default_lang', None),
        stripping=getattr(args, 'stripping', False),
        output_basename=getattr(args, 'output_basename', 'Localizable')
    )
    
    converter.parse_csv()
    plurals, regular_strings = converter.detect_plurals()
    
    key_header = converter.headers[converter.keys_column]
    
    # Determine source language (first in langs dict)
    source_language = next(iter(converter.langs.values()))
    
    xcstrings_data = {
        "sourceLanguage": source_language,
        "strings": {},
        "version": "1.0"
    }
    
    # Add regular strings
    for row in regular_strings:
        key = row[key_header]
        comment = converter.get_comment(row)
        
        string_data = {
            "extractionState": "manual",
            "localizations": {}
        }
        
        if comment:
            string_data["comment"] = comment
        
        for lang_name, lang_code in converter.langs.items():
            value = row.get(lang_name, '')
            if value:
                string_data["localizations"][lang_code] = {
                    "stringUnit": {
                        "state": "translated",
                        "value": value
                    }
                }
        
        xcstrings_data["strings"][key] = string_data
    
    # Add plurals
    for base_key, quantities in plurals.items():
        comment = next((converter.get_comment(row) for row in quantities.values() if converter.get_comment(row)), '')
        
        string_data = {
            "extractionState": "manual",
            "localizations": {}
        }
        
        if comment:
            string_data["comment"] = comment
        
        for lang_name, lang_code in converter.langs.items():
            variations = {"plural": {}}
            
            for quantity, row in quantities.items():
                value = row.get(lang_name, '')
                if value:
                    variations["plural"][quantity] = {
                        "stringUnit": {
                            "state": "translated",
                            "value": value
                        }
                    }
            
            if variations["plural"]:
                string_data["localizations"][lang_code] = {
                    "variations": variations
                }
        
        xcstrings_data["strings"][base_key] = string_data
    
    # Write file
    output_file = os.path.join(converter.output_dir, f'{converter.output_basename}.xcstrings')
    os.makedirs(converter.output_dir, exist_ok=True)
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(xcstrings_data, f, indent=2, ensure_ascii=False)
    
    print(f"Created: {output_file}")
    return output_file


def csv2strings(args):
    """Convert CSV to iOS .strings files (matches Babelish csv2strings)"""
    converter = BabelishConverter(
        filename=args.filename,
        langs=args.langs,
        csv_separator=args.csv_separator,
        keys_column=args.keys_column,
        comments_column=args.comments_column,
        state_column=args.state_column,
        excluded_states=args.excluded_states,
        output_dir=args.output_dir,
        plurals_support=args.plurals_support,
        default_lang=getattr(args, 'default_lang', None),
        stripping=getattr(args, 'stripping', False),
        output_basename=getattr(args, 'output_basename', 'Localizable')
    )
    
    converter.parse_csv()
    plurals, regular_strings = converter.detect_plurals()
    
    key_header = converter.headers[converter.keys_column]
    created_files = []
    
    for lang_name, lang_code in converter.langs.items():
        # Create language directory
        lang_dir = f"{lang_code}.lproj"
        full_dir = os.path.join(converter.output_dir, lang_dir)
        os.makedirs(full_dir, exist_ok=True)
        
        # Generate .strings content (regular strings only)
        strings_lines = []
        
        # Add regular strings
        for row in regular_strings:
            key = row[key_header]
            value = row.get(lang_name, '')
            comment = converter.get_comment(row)
            
            if comment:
                strings_lines.append(f'/* {comment} */')
            
            # Escape quotes and newlines in value
            escaped_value = value.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')
            strings_lines.append(f'"{key}" = "{escaped_value}";')
            strings_lines.append('')
        
        # Write .strings file
        strings_output_file = os.path.join(full_dir, f'{converter.output_basename}.strings')
        with open(strings_output_file, 'w', encoding='utf-8') as f:
            f.write('\n'.join(strings_lines))
        
        created_files.append(strings_output_file)
        print(f"Created: {strings_output_file}")
        
        # Generate .stringsdict file if there are plurals
        if plurals and converter.plurals_support:
            stringsdict_content = generate_stringsdict_content(plurals, lang_name, converter)
            
            stringsdict_output_file = os.path.join(full_dir, f'{converter.output_basename}.stringsdict')
            with open(stringsdict_output_file, 'w', encoding='utf-8') as f:
                f.write(stringsdict_content)
            
            created_files.append(stringsdict_output_file)
            print(f"Created: {stringsdict_output_file}")
    
    return created_files


def generate_stringsdict_content(plurals: Dict[str, Dict[str, Dict]], lang_name: str, converter) -> str:
    """Generate iOS .stringsdict XML content for plurals"""
    lines = []
    lines.append('<?xml version="1.0" encoding="UTF-8"?>')
    lines.append('<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">')
    lines.append('<plist version="1.0">')
    lines.append('<dict>')
    
    for base_key, quantities in plurals.items():
        # Add key for this plural group
        lines.append(f'\t<key>{base_key}</key>')
        lines.append('\t<dict>')
        
        # NSStringLocalizedFormatKey
        lines.append('\t\t<key>NSStringLocalizedFormatKey</key>')
        lines.append(f'\t\t<string>%#@{base_key}@</string>')
        
        # Plural rule key
        lines.append(f'\t\t<key>{base_key}</key>')
        lines.append('\t\t<dict>')
        
        # NSStringFormatSpecTypeKey
        lines.append('\t\t\t<key>NSStringFormatSpecTypeKey</key>')
        lines.append('\t\t\t<string>NSStringPluralRuleType</string>')
        
        # NSStringFormatValueTypeKey  
        lines.append('\t\t\t<key>NSStringFormatValueTypeKey</key>')
        lines.append('\t\t\t<string>d</string>')
        
        # Add plural quantities
        for quantity, row_data in quantities.items():
            value = row_data.get(lang_name, '')
            if value:
                # Escape XML characters
                escaped_value = (value.replace('&', '&amp;')
                                    .replace('<', '&lt;')
                                    .replace('>', '&gt;')
                                    .replace('"', '&quot;')
                                    .replace("'", '&apos;'))
                
                lines.append(f'\t\t\t<key>{quantity}</key>')
                lines.append(f'\t\t\t<string>{escaped_value}</string>')
        
        lines.append('\t\t</dict>')
        lines.append('\t</dict>')
    
    lines.append('</dict>')
    lines.append('</plist>')
    
    return '\n'.join(lines)


def parse_langs_option(langs_str: str) -> Dict[str, str]:
    """Parse the -L option string into language mapping dict"""
    langs = {}
    if not langs_str:
        return langs
    
    # Handle both "English:en,French:fr" and ["English:en", "French:fr"] formats
    if isinstance(langs_str, list):
        pairs = langs_str
    else:
        pairs = langs_str.split(',')
    
    for pair in pairs:
        if ':' in pair:
            lang_name, lang_code = pair.split(':', 1)
            langs[lang_name.strip()] = lang_code.strip()
        else:
            raise ValueError(f"Invalid language mapping format: {pair}. Use 'Name:code' format.")
    
    return langs


def main():
    parser = argparse.ArgumentParser(
        description='Babelish-compatible CSV converter',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Common options for all CSV conversion commands
    def add_common_csv_options(subparser):
        subparser.add_argument('-i', '--filename', required=True, 
                              help='CSV file to convert from')
        subparser.add_argument('-L', '--langs', required=True,
                              help='Languages to convert. i.e. "English:en,French:fr"')
        
        # Optional options matching Babelish
        subparser.add_argument('-x', '--excluded-states', nargs='*', default=[],
                              help='Exclude rows with given state')
        subparser.add_argument('-s', '--state-column', type=int,
                              help='Position of column for state if any')
        subparser.add_argument('-k', '--keys-column', type=int, default=0,
                              help='Position of column for keys')
        subparser.add_argument('-C', '--comments-column', type=int,
                              help='Position of column for comments if any')
        subparser.add_argument('-l', '--default-lang',
                              help='Default language to use for empty values if any')
        subparser.add_argument('-S', '--csv-separator', default=',',
                              help='CSV column separator character, uses \',\' by default')
        subparser.add_argument('-d', '--output-dir', default='./',
                              help='Path of output files')
        subparser.add_argument('-o', '--output-basename', default='Localizable',
                              help='Basename of output files')
        subparser.add_argument('-N', '--stripping', action='store_true',
                              help='Strips values of spreadsheet')
        subparser.add_argument('-P', '--plurals-support', action='store_true',
                              help='Enable plural support with CLDR rules')
    
    # csv2android subcommand
    android_parser = subparsers.add_parser('csv2android', 
                                          help='Convert CSV file to Android XML')
    add_common_csv_options(android_parser)
    
    # csv2xcstrings subcommand  
    xcstrings_parser = subparsers.add_parser('csv2xcstrings',
                                           help='Convert CSV file to iOS String Catalog')
    add_common_csv_options(xcstrings_parser)
    
    # csv2strings subcommand
    strings_parser = subparsers.add_parser('csv2strings',
                                         help='Convert CSV file to iOS .strings files')
    add_common_csv_options(strings_parser)
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return 1
    
    try:
        # Parse language mappings
        if hasattr(args, 'langs'):
            args.langs = parse_langs_option(args.langs)
            if not args.langs:
                print("Error: No valid language mappings provided with -L option")
                return 1
        
        # Execute the appropriate command
        if args.command == 'csv2android':
            csv2android(args)
        elif args.command == 'csv2xcstrings':
            csv2xcstrings(args)
        elif args.command == 'csv2strings':
            csv2strings(args)
        
        return 0
        
    except Exception as e:
        print(f"Error: {e}")
        return 1


if __name__ == '__main__':
    exit(main())