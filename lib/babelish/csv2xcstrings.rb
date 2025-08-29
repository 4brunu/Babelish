require 'json'
require_relative 'csv2base'

module Babelish
  class CSV2XCStrings < Csv2Base
    attr_accessor :languages

    def language_filepaths(language)
      require 'pathname'
      filepaths = []
      if language.regions.empty?
        filepaths << Pathname.new(@output_dir) + "#{output_basename}.#{extension}"
      else
        language.regions.each do |region|
          filepaths << Pathname.new(@output_dir) + "#{output_basename}.#{extension}"
        end
      end
      filepaths
    end

    def extension
      "xcstrings"
    end

    def output_basename
      @output_basename || 'Localizable'
    end

    def convert(name = @csv_filename)
      return super unless @plurals_support

      # Load CSV data for plural processing
      csv_data = load_csv_data
      plurals, regular_strings = @plural_handler.detect_plurals(csv_data)

      rowIndex = 0
      excludedCols = []
      defaultCol = 0

      # Process regular strings using existing logic but with filtered data
      regular_strings.each_with_index do |row_data, idx|
        next if row_data['Variables'].nil? || row_data['Variables'].empty?

        if rowIndex == 0
          # Set up columns based on first regular string row
          @headers.each_with_index do |header, i|
            next if header == 'Variables' || header == 'Comments' || header == 'Type'
            
            defaultCol = i if self.default_lang == header
            (excludedCols << i and next) unless @langs.has_key?(header)

            language = Language.new(header)
            if @langs[header].is_a?(Array)
              @langs[header].each do |id|
                language.add_language_id(id.to_s)
              end
            else
              language.add_language_id(@langs[header].to_s)
            end
            @languages[i] = language
          end
        end

        # Process regular string content
        @headers.each_with_index do |header, i|
          next if excludedCols.include?(i) || header == 'Variables' || header == 'Comments' || header == 'Type'

          key = row_data['Variables']
          comment = row_data['Comments']
          key.strip! if @stripping
          default_value = self.default_lang ? row_data[self.default_lang] : nil
          value = self.process_value(row_data[header], default_value)
          @comments[key] = comment
          @languages[i].add_content_pair(key, value) if @languages[i]
        end

        rowIndex += 1
      end

      # Store plurals data for xcstrings generation
      @plurals_hash = plurals

      write_content
    end

    def plurals_hash
      @plurals_hash || {}
    end

    def write_content
      info = "List of created files:\n"
      count = 0
      
      file_path = @ignore_lang_path ? default_filepath : Pathname.new(@output_dir) + "#{output_basename}.#{extension}"
      file = create_file_from_path(file_path)
      
      xcstrings_data = {
        "sourceLanguage" => determine_source_language,
        "strings" => {},
        "version" => "1.0"
      }
      
      # Add regular strings
      keys.each do |key|
        next if key.nil? || key.empty?
        
        string_entry = {
          "extractionState" => "manual"
        }
        
        if @comments[key] && !@comments[key].empty?
          string_entry["comment"] = @comments[key]
        end
        
        localizations = {}
        @languages.each do |language|
          next if language.nil? || language.content.nil?
          
          value = language.content[key]
          next if value.nil? || value.empty?
          
          if language.regions && !language.regions.empty?
            language.regions.each do |region|
              lang_code = "#{language.code}-#{region}"
              next if lang_code.nil?
              
              localizations[lang_code] = {
                "stringUnit" => {
                  "state" => "translated",
                  "value" => value
                }
              }
            end
          else
            lang_code = language.code
            next if lang_code.nil?
            
            localizations[lang_code] = {
              "stringUnit" => {
                "state" => "translated", 
                "value" => value
              }
            }
          end
        end
        
        string_entry["localizations"] = localizations unless localizations.empty?
        xcstrings_data["strings"][key] = string_entry unless localizations.empty?
      end
      
      # Add plurals if they exist
      if has_plurals?
        add_plurals_to_xcstrings(xcstrings_data)
      end
      
      file.write(JSON.pretty_generate(xcstrings_data))
      info += "- #{File.absolute_path(file)}\n"
      count += 1
      file.close
      
      info = "Created #{count} files.\n" + info
      return info
    end
    
    private
    
    def determine_source_language
      source_lang = 'en'
      
      @languages.each do |language|
        next if language.nil?
        
        if language.regions.any? { |code| code == 'en' || code.start_with?('en-') }
          source_lang = 'en'
          break
        elsif language.code == 'en' || language.code&.start_with?('en-')
          source_lang = 'en'
          break
        end
      end
      
      if source_lang == 'en' && !@languages.any? { |lang| lang&.code == 'en' || lang&.regions&.include?('en') }
        first_lang = @languages.find { |lang| !lang.nil? && !lang.regions.empty? }
        source_lang = first_lang&.regions&.first || first_lang&.code || 'en'
      end
      
      source_lang
    end
    
    def add_plurals_to_xcstrings(xcstrings_data)
      return if plurals_hash.empty?

      plurals_hash.each do |base_key, plural_entries|
        string_entry = {
          "extractionState" => "manual"
        }

        # Add comment if any of the plural entries have one
        comment = plural_entries.values.map { |row| row['Comments'] }.find { |c| c && !c.empty? }
        string_entry["comment"] = comment if comment

        localizations = {}
        
        @languages.each do |language|
          next if language.nil?

          language_header = find_language_header_for_language(language)
          next unless language_header

          lang_code = if language.regions && !language.regions.empty?
            "#{language.code}-#{language.regions.first}"
          else
            language.code
          end
          
          next if lang_code.nil?

          # Create plural variations for this language
          plural_variations = {}
          
          plural_entries.each do |quantity, row_data|
            value = row_data[language_header]
            next if value.nil? || value.empty?

            processed_value = process_value(value, nil)
            plural_variations[quantity] = {
              "stringUnit" => {
                "state" => "translated",
                "value" => processed_value
              }
            }
          end

          next if plural_variations.empty?

          localizations[lang_code] = {
            "variations" => {
              "plural" => plural_variations
            }
          }
        end

        next if localizations.empty?

        string_entry["localizations"] = localizations
        xcstrings_data["strings"][base_key] = string_entry
      end
    end

    def find_language_header_for_language(language)
      return nil unless @headers
      
      @headers.find do |header|
        next if ['Variables', 'Comments', 'Type'].include?(header)
        @langs[header] == language.code || 
        (@langs[header].is_a?(Array) && @langs[header].include?(language.code))
      end
    end

    def hash_to_output(content = {})
      ""
    end
  end
end