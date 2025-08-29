#!/usr/bin/env python3
"""
Complete CSV to Android XML and iOS String Catalog converter
Supports all Babelish features including state management, custom separators, and column positions.
"""

import csv
import json
import os
import argparse
import re
from typing import Dict, List, Tuple, Optional, Union


# Language mapping with smart defaults (60+ languages)
LANGUAGE_MAPPINGS = {
    # English variants
    'english': 'en', 'en': 'en', 'eng': 'en', 'en_us': 'en', 'en-us': 'en',
    'american': 'en', 'british': 'en-gb', 'en_gb': 'en-gb', 'en-gb': 'en-gb',
    
    # Romance languages
    'french': 'fr', 'français': 'fr', 'francais': 'fr', 'fr': 'fr', 'french_fr': 'fr',
    'spanish': 'es', 'español': 'es', 'espanol': 'es', 'es': 'es', 'castilian': 'es',
    'italian': 'it', 'italiano': 'it', 'it': 'it',
    'portuguese': 'pt', 'português': 'pt', 'portugues': 'pt', 'pt': 'pt',
    'brazilian': 'pt-br', 'pt_br': 'pt-br', 'pt-br': 'pt-br',
    
    # Germanic languages
    'german': 'de', 'deutsch': 'de', 'de': 'de', 'german_de': 'de',
    'dutch': 'nl', 'nederlands': 'nl', 'nl': 'nl', 'flemish': 'nl',
    'swedish': 'sv', 'svenska': 'sv', 'sv': 'sv',
    'norwegian': 'no', 'norsk': 'no', 'no': 'no', 'nb': 'nb', 'nn': 'nn',
    'danish': 'da', 'dansk': 'da', 'da': 'da',
    
    # Slavic languages
    'russian': 'ru', 'русский': 'ru', 'ru': 'ru',
    'polish': 'pl', 'polski': 'pl', 'pl': 'pl',
    'czech': 'cs', 'čeština': 'cs', 'cs': 'cs',
    'slovak': 'sk', 'slovenčina': 'sk', 'sk': 'sk',
    'ukrainian': 'uk', 'українська': 'uk', 'uk': 'uk',
    'bulgarian': 'bg', 'български': 'bg', 'bg': 'bg',
    
    # East Asian languages
    'chinese': 'zh', '中文': 'zh', 'zh': 'zh', 'mandarin': 'zh',
    'simplified chinese': 'zh-cn', 'zh-cn': 'zh-cn', 'zh_cn': 'zh-cn',
    'traditional chinese': 'zh-tw', 'zh-tw': 'zh-tw', 'zh_tw': 'zh-tw',
    'japanese': 'ja', '日本語': 'ja', 'ja': 'ja',
    'korean': 'ko', '한국어': 'ko', 'ko': 'ko',
    
    # Middle Eastern & African languages
    'arabic': 'ar', 'العربية': 'ar', 'ar': 'ar',
    'hebrew': 'he', 'עברית': 'he', 'he': 'he',
    'persian': 'fa', 'فارسی': 'fa', 'fa': 'fa', 'farsi': 'fa',
    'turkish': 'tr', 'türkçe': 'tr', 'tr': 'tr',
    
    # Indian languages
    'hindi': 'hi', 'हिन्दी': 'hi', 'hi': 'hi',
    'bengali': 'bn', 'বাংলা': 'bn', 'bn': 'bn',
    'tamil': 'ta', 'தமிழ்': 'ta', 'ta': 'ta',
    
    # Other European languages
    'greek': 'el', 'ελληνικά': 'el', 'el': 'el',
    'finnish': 'fi', 'suomi': 'fi', 'fi': 'fi',
    'hungarian': 'hu', 'magyar': 'hu', 'hu': 'hu',
    'romanian': 'ro', 'română': 'ro', 'ro': 'ro',
    
    # Southeast Asian languages
    'thai': 'th', 'ไทย': 'th', 'th': 'th',
    'vietnamese': 'vi', 'tiếng việt': 'vi', 'vi': 'vi',
    'indonesian': 'id', 'bahasa indonesia': 'id', 'id': 'id',
    'malay': 'ms', 'bahasa melayu': 'ms', 'ms': 'ms',
}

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


class CSVConverter:
    def __init__(self, input_file: str, separator: str = ',', 
                 keys_column: int = 0, comments_column: Optional[int] = None,
                 state_column: Optional[int] = None, excluded_states: List[str] = None):
        self.input_file = input_file
        self.separator = separator
        self.keys_column = keys_column
        self.comments_column = comments_column
        self.state_column = state_column
        self.excluded_states = excluded_states or []
        
        self.data = []
        self.headers = []
        self.detected_languages = {}
        self.source_language = 'en'
        
    def parse_csv(self) -> Tuple[List[Dict], List[str]]:
        """Parse CSV file with flexible column support"""
        print(f"Parsing CSV with separator '{self.separator}'")
        
        with open(self.input_file, 'r', encoding='utf-8') as file:
            # Detect delimiter if not specified
            if self.separator == 'auto':
                sample = file.read(1024)
                file.seek(0)
                sniffer = csv.Sniffer()
                try:
                    self.separator = sniffer.sniff(sample).delimiter
                    print(f"Auto-detected separator: '{self.separator}'")
                except:
                    self.separator = ','
                    print("Failed to auto-detect, using default comma")
            
            reader = csv.reader(file, delimiter=self.separator)
            rows = list(reader)
            
        if not rows:
            raise ValueError("CSV file is empty")
            
        # Parse headers
        self.headers = rows[0]
        print(f"Headers: {self.headers}")
        
        # Validate column positions
        max_col = len(self.headers) - 1
        if self.keys_column > max_col:
            raise ValueError(f"Keys column {self.keys_column} exceeds available columns (0-{max_col})")
        if self.comments_column is not None and self.comments_column > max_col:
            raise ValueError(f"Comments column {self.comments_column} exceeds available columns (0-{max_col})")
        if self.state_column is not None and self.state_column > max_col:
            raise ValueError(f"State column {self.state_column} exceeds available columns (0-{max_col})")
        
        # Convert rows to dictionaries for easier access
        for row in rows[1:]:
            if len(row) != len(self.headers):
                continue  # Skip malformed rows
                
            row_dict = {}
            for i, header in enumerate(self.headers):
                row_dict[header] = row[i] if i < len(row) else ''
            
            # Apply state filtering
            if self.state_column is not None:
                state_value = row[self.state_column] if self.state_column < len(row) else ''
                if state_value and state_value in self.excluded_states:
                    print(f"Excluding row with state: {state_value}")
                    continue
            
            # Skip empty key rows
            key_value = row[self.keys_column] if self.keys_column < len(row) else ''
            if not key_value or not key_value.strip():
                continue
                
            self.data.append(row_dict)
        
        print(f"Loaded {len(self.data)} rows from CSV")
        return self.data, self.headers
        
    def detect_languages(self) -> Dict[str, str]:
        """Auto-detect languages from headers"""
        detected = {}
        
        # Get column names, excluding system columns
        system_columns = set()
        system_columns.add(self.headers[self.keys_column])  # Keys column
        if self.comments_column is not None:
            system_columns.add(self.headers[self.comments_column])
        if self.state_column is not None:
            system_columns.add(self.headers[self.state_column])
        
        # Also exclude common system column names
        system_columns.update({'Variables', 'Comments', 'State', 'Type', 'Notes'})
        
        for header in self.headers:
            if header in system_columns:
                continue
                
            # Try to match the header to a language code
            normalized = header.lower().strip()
            if normalized in LANGUAGE_MAPPINGS:
                detected[header] = LANGUAGE_MAPPINGS[normalized]
            else:
                # Fallback: treat as language code directly
                detected[header] = normalized[:2] if len(normalized) >= 2 else normalized
        
        print(f"Detected languages: {detected}")
        
        # Set source language (prefer English variants)
        for lang_name, lang_code in detected.items():
            if lang_code.startswith('en'):
                self.source_language = lang_code
                break
        
        print(f"Source language: {self.source_language}")
        self.detected_languages = detected
        return detected
        
    def detect_plurals(self) -> Tuple[Dict[str, Dict[str, Dict]], List[Dict]]:
        """Detect plural patterns in CSV data"""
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
        
        print(f"Found {len(regular_strings)} regular strings and {len(plurals)} plural groups")
        if plurals:
            print("Plural groups found:")
            for base_key, quantities in plurals.items():
                print(f"  {base_key}: {', '.join(quantities.keys())}")
        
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
            r'\\[nrt]',          # Escape sequences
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
    
    def generate_android_xml(self, output_dir: str = './') -> List[str]:
        """Generate Android XML files for all detected languages"""
        plurals, regular_strings = self.detect_plurals()
        created_files = []
        key_header = self.headers[self.keys_column]
        
        html_count = 0
        cdata_count = 0
        
        for lang_name, lang_code in self.detected_languages.items():
            # Create values directory
            values_dir = f"values-{lang_code}" if lang_code != self.source_language else "values"
            full_dir = os.path.join(output_dir, values_dir)
            os.makedirs(full_dir, exist_ok=True)
            
            # Generate XML content
            xml_lines = ['<?xml version="1.0" encoding="utf-8"?>', '<resources>']
            
            # Add regular strings
            for row in regular_strings:
                key = row[key_header]
                value = row.get(lang_name, '')
                comment = self.get_comment(row)
                
                if comment:
                    xml_lines.append(f'\t<!-- {comment} -->')
                
                if self.contains_complex_content(value):
                    html_count += 1
                    escaped_value = self.escape_for_android(value, force_cdata=True)
                    if '<![CDATA[' in escaped_value:
                        cdata_count += 1
                    xml_lines.append(f'\t<string name="{key}" formatted="true">{escaped_value}</string>')
                else:
                    escaped_value = self.escape_for_android(value)
                    xml_lines.append(f'\t<string name="{key}">{escaped_value}</string>')
            
            # Add plurals
            for base_key, quantities in plurals.items():
                # Get comment from any plural entry
                comment = next((self.get_comment(row) for row in quantities.values() if self.get_comment(row)), '')
                
                xml_lines.append(f'\t<plurals name="{base_key}">')
                if comment:
                    xml_lines.append(f'\t\t<!-- {comment} -->')
                
                # Sort quantities by CLDR order
                sorted_quantities = []
                lang_plural_rules = PLURAL_RULES.get(lang_code, ['other'])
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
                        item_comment = self.get_comment(row)
                        
                        if item_comment and item_comment != comment:
                            xml_lines.append(f'\t\t<!-- {item_comment} -->')
                        
                        escaped_value = self.escape_for_android(value)
                        xml_lines.append(f'\t\t<item quantity="{quantity}">{escaped_value}</item>')
                
                xml_lines.append('\t</plurals>')
            
            xml_lines.append('</resources>')
            
            # Write file
            output_file = os.path.join(full_dir, 'strings.xml')
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write('\n'.join(xml_lines))
            
            created_files.append(output_file)
            print(f"  Created: {output_file}")
        
        if html_count > 0:
            print(f"Found {html_count} strings with HTML formatting")
        if cdata_count > 0:
            print(f"Found {cdata_count} strings that will use CDATA")
        
        return created_files
        
    def generate_xcstrings(self, output_file: str = './Localizable.xcstrings') -> str:
        """Generate iOS String Catalog (.xcstrings) file"""
        plurals, regular_strings = self.detect_plurals()
        key_header = self.headers[self.keys_column]
        
        xcstrings_data = {
            "sourceLanguage": self.source_language,
            "strings": {},
            "version": "1.0"
        }
        
        # Add regular strings
        for row in regular_strings:
            key = row[key_header]
            comment = self.get_comment(row)
            
            string_data = {
                "extractionState": "manual",
                "localizations": {}
            }
            
            if comment:
                string_data["comment"] = comment
            
            for lang_name, lang_code in self.detected_languages.items():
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
            comment = next((self.get_comment(row) for row in quantities.values() if self.get_comment(row)), '')
            
            string_data = {
                "extractionState": "manual",
                "localizations": {}
            }
            
            if comment:
                string_data["comment"] = comment
            
            for lang_name, lang_code in self.detected_languages.items():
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
        output_dir = os.path.dirname(output_file) or './'
        os.makedirs(output_dir, exist_ok=True)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(xcstrings_data, f, indent=2, ensure_ascii=False)
        
        print(f"  Created: {output_file}")
        return output_file


def main():
    parser = argparse.ArgumentParser(
        description='Complete CSV to Android XML and iOS String Catalog converter with full Babelish compatibility',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Column Position Examples:
  --keys-column 0        # Variables column is first (default)
  --comments-column 4    # Comments column is 5th column
  --state-column 2       # State column is 3rd column

Separator Examples:
  --separator ","        # Comma separated (default)
  --separator ";"        # Semicolon separated
  --separator "\\t"       # Tab separated
  --separator "auto"     # Auto-detect separator

State Management Examples:
  --excluded-states "draft" "review"  # Exclude rows with these states
  
Usage Examples:
  # Basic usage with auto-detection
  python3 csv_converter_complete.py -i input.csv --android --ios
  
  # With semicolon separator and comments
  python3 csv_converter_complete.py -i input.csv --separator ";" --comments-column 3 --android
  
  # With state filtering
  python3 csv_converter_complete.py -i input.csv --state-column 2 --excluded-states "draft" --android
        """
    )
    
    parser.add_argument('-i', '--input', required=True, help='Input CSV file')
    parser.add_argument('-o', '--output-dir', default='./', help='Output directory (default: current)')
    
    # Format options
    parser.add_argument('--android', action='store_true', help='Generate Android XML files')
    parser.add_argument('--ios', action='store_true', help='Generate iOS String Catalog file')
    parser.add_argument('--android-only', action='store_true', help='Generate only Android XML files')
    parser.add_argument('--ios-only', action='store_true', help='Generate only iOS String Catalog file')
    
    # CSV parsing options
    parser.add_argument('--separator', default=',', help='CSV separator character (default: comma)')
    parser.add_argument('--keys-column', type=int, default=0, help='Position of keys column (default: 0)')
    parser.add_argument('--comments-column', type=int, help='Position of comments column')
    parser.add_argument('--state-column', type=int, help='Position of state column')
    
    # Filtering options
    parser.add_argument('--excluded-states', nargs='*', default=[], help='States to exclude from processing')
    
    # Output options
    parser.add_argument('--android-basename', default='strings.xml', help='Android output filename')
    parser.add_argument('--ios-basename', default='Localizable.xcstrings', help='iOS output filename')
    
    # Utility options
    parser.add_argument('--list-languages', action='store_true', help='Show detected languages and exit')
    
    args = parser.parse_args()
    
    # Set format defaults if none specified
    if not any([args.android, args.ios, args.android_only, args.ios_only]):
        args.android = True
        args.ios = True
    
    if args.android_only:
        args.android, args.ios = True, False
    if args.ios_only:
        args.android, args.ios = False, True
    
    try:
        # Initialize converter
        converter = CSVConverter(
            input_file=args.input,
            separator=args.separator,
            keys_column=args.keys_column,
            comments_column=args.comments_column,
            state_column=args.state_column,
            excluded_states=args.excluded_states
        )
        
        # Parse CSV
        converter.parse_csv()
        languages = converter.detect_languages()
        
        if not languages:
            print("❌ No languages detected in CSV headers")
            return 1
        
        if args.list_languages:
            print("Detected languages:")
            for lang_name, lang_code in languages.items():
                print(f"  {lang_name}: {lang_code}")
            return 0
        
        plurals, regular_strings = converter.detect_plurals()
        
        print(f"\n📊 Processing Summary:")
        print(f"Source language: {converter.source_language}")
        print(f"Languages: {len(languages)}")
        print(f"Regular strings: {len(regular_strings)}")
        print(f"Plural groups: {len(plurals)}")
        
        # Generate files
        created_files = []
        
        if args.android:
            print(f"\n🤖 Generating Android XML files...")
            android_files = converter.generate_android_xml(args.output_dir)
            created_files.extend(android_files)
        
        if args.ios:
            print(f"\n🍎 Generating iOS String Catalog...")
            ios_file = converter.generate_xcstrings(
                os.path.join(args.output_dir, args.ios_basename)
            )
            created_files.append(ios_file)
        
        print(f"\n✅ Conversion completed successfully!")
        print(f"📱 Android support: {'✅ Enabled' if args.android else '❌ Disabled'}")
        print(f"🍎 iOS support: {'✅ Enabled' if args.ios else '❌ Disabled'}")
        print(f"📄 Comments support: {'✅ Enabled' if args.comments_column is not None else '❌ Disabled'}")
        print(f"🎛️ State filtering: {'✅ Enabled' if args.state_column is not None else '❌ Disabled'}")
        print(f"🔧 Custom separator: {'✅ Enabled' if args.separator != ',' else '❌ Using default'}")
        
        return 0
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return 1


if __name__ == '__main__':
    exit(main())