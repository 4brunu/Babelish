require 'twitter_cldr'

module Babelish
  class PluralHandler
    CLDR_CATEGORIES = %w[zero one two few many other].freeze
    
    def initialize
      TwitterCldr.locale = :en
    end
    
    def detect_plurals(csv_data)
      plurals = {}
      regular_strings = []
      
      csv_data.each do |row|
        key = row['Variables']
        next if key.nil? || key.empty?
        
        if plural_key?(key)
          base_key, quantity = parse_plural_key(key)
          
          # Validate quantity is a known CLDR category
          unless CLDR_CATEGORIES.include?(quantity)
            puts "Warning: Unknown plural quantity '#{quantity}' for key '#{key}'. Valid categories: #{CLDR_CATEGORIES.join(', ')}"
            next
          end
          
          plurals[base_key] ||= {}
          plurals[base_key][quantity] = row
        else
          regular_strings << row
        end
      end
      
      # Validate plural groups
      validate_plural_groups(plurals)
      
      [plurals, regular_strings]
    end
    
    def plural_key?(key)
      key.match?(/^.+\.(zero|one|two|few|many|other)$/)
    end
    
    def parse_plural_key(key)
      match = key.match(/^(.+)\.(zero|one|two|few|many|other)$/)
      return [match[1], match[2]] if match
      [key, nil]
    end
    
    def required_quantities_for_language(language_code)
      begin
        locale = normalize_locale(language_code)
        
        # Get all possible categories that this language's plural rule can return
        categories = []
        test_numbers = [0, 1, 2, 3, 4, 5, 11, 21, 22, 101, 102]
        
        test_numbers.each do |n|
          category = TwitterCldr.with_locale(locale) do
            TwitterCldr::Formatters::Plurals::Rules.rule_for(n).to_s
          end
          categories << category unless categories.include?(category)
        end
        
        # Ensure we always have 'other' as a fallback
        categories << 'other' unless categories.include?('other')
        categories.sort
      rescue => e
        puts "Warning: Could not determine plural rules for #{language_code}, using default categories: #{e.message}"
        # Return common CLDR categories for most languages
        case language_code.to_s.downcase
        when 'en', 'de', 'it', 'es', 'pt', 'da', 'no', 'sv', 'fi', 'nl'
          ['one', 'other']
        when 'fr'
          ['one', 'other'] 
        when 'ru', 'uk', 'pl'
          ['one', 'few', 'many', 'other']
        when 'ar'
          ['zero', 'one', 'two', 'few', 'many', 'other']
        else
          ['other']
        end
      end
    end
    
    def validate_plural_completeness(plural_group, language_code)
      required = required_quantities_for_language(language_code)
      existing = plural_group.keys
      
      missing = required - existing
      extra = existing - CLDR_CATEGORIES
      
      {
        missing: missing,
        extra: extra,
        valid: missing.empty? && extra.empty?
      }
    end
    
    def auto_fill_missing_quantities(plural_group, language_code)
      required = required_quantities_for_language(language_code)
      existing = plural_group.keys
      missing = required - existing
      
      return plural_group if missing.empty?
      
      # Use 'other' as fallback, or 'one' if 'other' doesn't exist
      fallback_key = plural_group.key?('other') ? 'other' : plural_group.keys.first
      fallback_row = plural_group[fallback_key]
      
      return plural_group unless fallback_row
      
      missing.each do |quantity|
        # Create a copy of the fallback row with the new quantity
        new_row = fallback_row.dup
        base_key = parse_plural_key(fallback_row['Variables'])[0]
        new_row['Variables'] = "#{base_key}.#{quantity}"
        plural_group[quantity] = new_row
        
        puts "Auto-filled missing '#{quantity}' for #{language_code} using '#{fallback_key}' as template"
      end
      
      plural_group
    end
    
    def validate_format_consistency(plural_group)
      format_patterns = {}
      inconsistent = []
      
      plural_group.each do |quantity, row|
        row.each do |lang, value|
          next if ['Variables', 'Comments', 'Type'].include?(lang)
          next if value.nil? || value.empty?
          
          # Extract format specifiers like %d, %@, %s, etc.
          formats = value.scan(/%[@difs]|\{[^}]+\}/).sort
          
          format_patterns[lang] ||= formats
          if format_patterns[lang] != formats
            inconsistent << {
              language: lang,
              quantity: quantity,
              expected: format_patterns[lang],
              actual: formats,
              value: value
            }
          end
        end
      end
      
      inconsistent
    end
    
    private
    
    def normalize_locale(language_code)
      # Convert common language codes to TwitterCldr format
      code = language_code.to_s.downcase.gsub('-', '_')
      
      # Handle common mappings
      locale_mappings = {
        'en_us' => :en,
        'en_gb' => :en,
        'fr_fr' => :fr,
        'es_es' => :es,
        'de_de' => :de,
        'pt_br' => :pt,
        'zh_cn' => :zh,
        'zh_tw' => :zh
      }
      
      return locale_mappings[code] if locale_mappings.key?(code)
      
      # Try base language code
      base_code = code.split('_').first.to_sym
      return base_code if TwitterCldr.supported_locale?(base_code)
      
      # Fallback to English
      :en
    end
    
    def validate_plural_groups(plurals)
      plurals.each do |base_key, plural_entries|
        # Check for format consistency
        inconsistencies = validate_format_consistency(plural_entries)
        unless inconsistencies.empty?
          puts "Warning: Format string inconsistencies found for '#{base_key}':"
          inconsistencies.each do |issue|
            puts "  - #{issue[:language]} '#{issue[:quantity]}': expected #{issue[:expected].inspect}, got #{issue[:actual].inspect}"
          end
        end
        
        # Check if at least 'other' is present (required fallback)
        unless plural_entries.key?('other')
          puts "Error: Plural group '#{base_key}' is missing required 'other' category"
        end
        
        # Warn about empty values
        plural_entries.each do |quantity, row_data|
          row_data.each do |language, value|
            next if ['Variables', 'Comments', 'Type'].include?(language)
            if value.nil? || value.empty?
              puts "Warning: Empty value for '#{base_key}.#{quantity}' in '#{language}'"
            end
          end
        end
      end
    end
  end
end