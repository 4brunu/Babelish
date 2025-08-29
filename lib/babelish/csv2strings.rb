require 'rexml/document'

module Babelish
  class CSV2Strings < Csv2Base
    attr_accessor :languages

    def language_filepaths(language)
      require 'pathname'
      filepaths = []
      if language.regions.empty?
        filepaths << Pathname.new(@output_dir) + "#{language.code}.lproj/#{output_basename}.#{extension}"
      else
        language.regions.each do |region|
          filepaths << Pathname.new(@output_dir) + "#{language.code}-#{region}.lproj/#{output_basename}.#{extension}"
        end
      end
      filepaths
    end

    def get_row_format(row_key, row_value, comment = nil, indentation = 0)
      entry = comment.to_s.empty? ? "" : "\n/* #{comment} */\n" 
      entry + "\"#{row_key}\"" + " " * indentation + " = \"#{row_value}\";\n"
    end

    def extension
      "strings"
    end

    def output_basename
      @output_basename || 'Localizable'
    end

    def plurals_hash
      @plurals_hash || {}
    end

    def stringsdict_filepaths(language)
      require 'pathname'
      filepaths = []
      if language.regions.empty?
        filepaths << Pathname.new(@output_dir) + "#{language.code}.lproj/#{output_basename}.stringsdict"
      else
        language.regions.each do |region|
          filepaths << Pathname.new(@output_dir) + "#{language.code}-#{region}.lproj/#{output_basename}.stringsdict"
        end
      end
      filepaths
    end

    def write_content
      return super unless has_plurals?

      # Process both regular strings and plurals
      info = "List of created files:\n"
      count = 0

      @languages.each do |language|
        next if language.nil?

        # Create regular .strings files
        files = []
        if @ignore_lang_path
          files << create_file_from_path(default_filepath)
        else
          language_filepaths(language).each do |filename|
            files << create_file_from_path(filename)
          end
        end

        # Write regular strings
        files.each do |file|
          file.write hash_to_output(language.content)
          info += "- #{File.absolute_path(file)}\n"
          count += 1
          file.close
        end

        # Create .stringsdict files if there are plurals
        if has_plurals?
          stringsdict_files = []
          if @ignore_lang_path
            stringsdict_path = Pathname.new(@output_dir) + "#{output_basename}.stringsdict"
            stringsdict_files << create_file_from_path(stringsdict_path)
          else
            stringsdict_filepaths(language).each do |filename|
              stringsdict_files << create_file_from_path(filename)
            end
          end

          stringsdict_files.each do |file|
            file.write generate_stringsdict_content(language)
            info += "- #{File.absolute_path(file)}\n"
            count += 1
            file.close
          end
        end
      end

      info = "Created #{count} files.\n" + info
      return info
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

      # Store plurals data for stringsdict generation
      @plurals_hash = plurals

      write_content
    end

    private

    def generate_stringsdict_content(language)
      return "" if plurals_hash.empty?

      doc = REXML::Document.new
      doc << REXML::XMLDecl.new('1.0', 'UTF-8')
      
      # Add DOCTYPE declaration
      doctype = REXML::DocType.new(['plist', 'PUBLIC', '"-//Apple//DTD PLIST 1.0//EN"', '"http://www.apple.com/DTDs/PropertyList-1.0.dtd"'])
      doc << doctype

      plist = doc.add_element('plist')
      plist.attributes['version'] = '1.0'
      root_dict = plist.add_element('dict')

      plurals_hash.each do |base_key, plural_entries|
        # Add key for this plural group
        root_dict.add_element('key').text = base_key
        
        plural_dict = root_dict.add_element('dict')
        
        # NSStringLocalizedFormatKey
        plural_dict.add_element('key').text = 'NSStringLocalizedFormatKey'
        plural_dict.add_element('string').text = "%#@#{base_key}@"
        
        # Plural rule key
        plural_dict.add_element('key').text = base_key
        rule_dict = plural_dict.add_element('dict')
        
        # NSStringFormatSpecTypeKey
        rule_dict.add_element('key').text = 'NSStringFormatSpecTypeKey'
        rule_dict.add_element('string').text = 'NSStringPluralRuleType'
        
        # NSStringFormatValueTypeKey
        rule_dict.add_element('key').text = 'NSStringFormatValueTypeKey'
        rule_dict.add_element('string').text = 'd'
        
        # Add plural quantities
        plural_entries.each do |quantity, row_data|
          language_header = find_language_header_for_language(language)
          next unless language_header && row_data[language_header]
          
          value = process_value(row_data[language_header], nil)
          next if value.nil? || value.empty?
          
          rule_dict.add_element('key').text = quantity
          rule_dict.add_element('string').text = value
        end
      end

      # Format the XML nicely
      formatter = REXML::Formatters::Pretty.new
      formatter.compact = true
      output = ""
      formatter.write(doc, output)
      output
    end

    def find_language_header_for_language(language)
      @headers.find do |header|
        next if ['Variables', 'Comments', 'Type'].include?(header)
        @langs[header] == language.code || 
        (@langs[header].is_a?(Array) && @langs[header].include?(language.code))
      end
    end
  end
end
