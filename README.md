[![Build Status](https://secure.travis-ci.org/netbe/Babelish.png?branch=master)](http://travis-ci.org/netbe/Babelish)
[![Code Climate](https://codeclimate.com/github/netbe/Babelish.png)](https://codeclimate.com/github/netbe/Babelish)[![Coverage Status](https://coveralls.io/repos/netbe/Babelish/badge.png)](https://coveralls.io/r/netbe/Babelish)
[![Gem Version](https://badge.fury.io/rb/babelish.svg)](http://badge.fury.io/rb/babelish)

![Docker](http://dockeri.co/image/netbe/babelish)

**Babelish : Chaotically confused, like Babel**

Originally created to deal with localizedStrings files (aka *CSV-to-iOS-Localizable.strings-converter*), this command tool now converts a csv file of translations into the below file formats and vice-versa:
* .strings (iOS)
* .xcstrings (iOS String Catalog - Xcode 15+)
* .xml (Android)
* .json
* .php

It can also fetch the csv file from GoogleDrive.

# Installation

`gem install babelish`

Requires Ruby 2.1.0 or above.

Or download [Latest Release](https://github.com/netbe/Babelish/releases/latest).

Or via docker: `docker run netbe/babelish babelish help`

# Usage

```
› babelish help                                                                                                                                                          18:21:30
Commands:
  babelish android2csv     # Convert .xml files to CSV file
  babelish csv2android     # Convert CSV file to .xml
  babelish csv2json        # Convert CSV file to .json
  babelish csv2php         # Convert CSV file to .php
  babelish csv2strings     # Convert CSV file to .strings
  babelish csv2xcstrings   # Convert CSV file to .xcstrings (iOS String Catalog)
  babelish csv_download    # Download Google Spreadsheet containing translations
  babelish help [COMMAND]  # Describe available commands or one specific command
  babelish init            # Create a configuration file from template
  babelish json2csv        # Convert .json files to CSV file
  babelish open FILE       # Open local csv file in default editor or Google Spreadsheet containing translations in default browser
  babelish php2csv         # Convert .php files to CSV file
  babelish strings2csv     # Convert .strings files to CSV file
  babelish version         # Display current version
  babelish xcstrings2csv   # Convert .xcstrings files to CSV file

Options:
      [--verbose], [--no-verbose]
  -c, [--config=CONFIG]            # Read configuration from given file
                                   # Default: .babelish
```

You can use a **configuration file** to hold all your commandline arguments into a file.
Place a `.babelish` file (YAML) in your repo where you will run the command. In case you need to reset the Google Drive token you have to delete the .babelish.token file.
See [.babelish.sample](.babelish.sample) file in the doc folder. as the possible values.

*For previous CSV-to-iOS-Localizable.strings-converter, rename your `.csvconverter` into `.babelish`.*

**Note for docker:** In order to export the output of a conversion, you will need to pipe the result out of the container. An example would be
```
› docker run netbe/babelish babelish csv2json >> some_file.json
```

**For more details, check the documentation:**
https://github.com/netbe/Babelish/wiki/How-to-Use

## Plurals Support (CLDR)

Babelish supports proper pluralization following Unicode CLDR (Common Locale Data Repository) rules for grammatically correct translations across all languages.

### CSV Format for Plurals:
```csv
Variables,English,French,Polish,Arabic,Comments,Type
app_title,My App,Mon App,Moja Aplikacja,تطبيقي,Application title,string
message_count.one,%d message,%d message,%d wiadomość,رسالة واحدة,Message count singular,plural
message_count.other,%d messages,%d messages,%d wiadomości,رسائل,Message count plural,plural
items_remaining.zero,No items,Aucun élément,Brak elementów,لا توجد عناصر,No items case,plural
items_remaining.one,1 item,1 élément,1 element,عنصر واحد,One item case,plural
items_remaining.few,%d items,%d éléments,%d elementy,عناصر,Few items case (Polish 2-4),plural
items_remaining.many,%d items,%d éléments,%d elementów,عناصر,Many items case (Polish 5+),plural
items_remaining.other,%d items,%d éléments,%d elementów,عناصر,Default case,plural
```

### CLDR Categories:
- **zero**: Special case for "no items" (not always 0!)
- **one**: Singular grammatical form
- **two**: Dual form (Arabic, Hebrew, etc.)
- **few**: Small group (Polish 2-4, Lithuanian 2-10)
- **many**: Large group (Polish 5+, Lithuanian 11+)
- **other**: Default/fallback (always required)

### Language-Specific Rules:
- **English/German/Spanish**: `one`, `other`
- **French**: `one`, `other`
- **Polish/Russian**: `one`, `few`, `many`, `other`
- **Arabic**: `zero`, `one`, `two`, `few`, `many`, `other`

### Usage with Plurals:

Convert CSV with plurals to iOS (creates .strings + .stringsdict):
```bash
babelish csv2strings -i translations.csv -L English:en,French:fr --plurals-support
```

Convert CSV with plurals to Android (creates XML with `<plurals>`):
```bash
babelish csv2android -i translations.csv -L English:en,French:fr --plurals-support
```

Convert CSV with plurals to String Catalog (creates .xcstrings with variations):
```bash
babelish csv2xcstrings -i translations.csv -L English:en,French:fr --plurals-support
```

### Generated Output Examples:

**iOS .stringsdict:**
```xml
<key>message_count</key>
<dict>
    <key>NSStringLocalizedFormatKey</key>
    <string>%#@message_count@</string>
    <key>message_count</key>
    <dict>
        <key>NSStringFormatSpecTypeKey</key>
        <string>NSStringPluralRuleType</string>
        <key>one</key>
        <string>%d message</string>
        <key>other</key>
        <string>%d messages</string>
    </dict>
</dict>
```

**Android strings.xml:**
```xml
<plurals name="message_count">
    <item quantity="one">%d message</item>
    <item quantity="other">%d messages</item>
</plurals>
```

**String Catalog (.xcstrings):**
```json
"message_count": {
    "localizations": {
        "en": {
            "variations": {
                "plural": {
                    "one": {"stringUnit": {"value": "%d message"}},
                    "other": {"stringUnit": {"value": "%d messages"}}
                }
            }
        }
    }
}
```

## Development

Run `bundle install` to install all the dependencies. Tests are done with `Test::Unit` so run `rake test` to run all the test suite.

# Todo & Known issues

See GitHub issues

# Privacy Policy

See [related infos](privacy-policy.md)
