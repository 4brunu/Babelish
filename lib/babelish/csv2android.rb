module Babelish
  class CSV2Android < Csv2Base
    attr_accessor :file_path

    def initialize(filename, langs, args = {})
      super(filename, langs, args)

      @file_path = args[:output_dir].to_s
      @output_basename = args[:output_basename].to_s
    end

    def language_filepaths(language)
      require 'pathname'
      output_name = "strings.xml"
      output_name = "#{@output_basename}.xml" unless @output_basename.empty?
      region = language.region.to_s.empty? ? "" : "-r#{language.region}"
      filepath = Pathname.new(@file_path) + "values-#{language.code}#{region}" + output_name
      return filepath ? [filepath] : []
    end

    def process_value(row_value, default_value)
      value = super(row_value, default_value)
      # if the value begins and ends with a quote we must leave them unescapted
      if value.size > 4 && value[0, 2] == "\\\"" && value[value.size - 2, value.size] == "\\\""
        value[0, 2] = "\""
        value[value.size - 2, value.size] = "\""
      end
      value.to_utf8
    end

    def get_row_format(row_key, row_value, comment = nil, indentation = 0)
      entry = comment.to_s.empty? ? "" : "\n\t<!-- #{comment} -->\n"
      entry + "\t<string name=\"#{row_key}\">#{row_value}</string>\n"
    end

    def hash_to_output(content = {})
      output = ''
      if content && content.size > 0
        output += "<?xml version=\"1.0\" encoding=\"utf-8\"?>\n"
        output += "<resources>\n"
        
        # Add regular strings
        content.each do |key, value|
          comment = @comments[key]
          output += get_row_format(key, value, comment)
        end
        
        # Add plurals if they exist
        if has_plurals?
          output += generate_plurals_xml
        end
        
        output += "</resources>\n"
      end
      return output
    end

    def extension
      "xml"
    end

    def convert(name = @csv_filename)
      if @plurals_support
        # Store plurals data before conversion
        csv_data = load_csv_data
        @plurals_hash = @plural_handler.detect_plurals(csv_data)[0]
        
        # Filter out plural keys from regular processing by modifying the CSV temporarily
        filtered_csv_path = create_filtered_csv(name)
        result = super(filtered_csv_path)
        File.delete(filtered_csv_path) if File.exist?(filtered_csv_path)
        result
      else
        super
      end
    end
    
    private
    
    def create_filtered_csv(original_path)
      filtered_path = "#{original_path}.filtered"
      CSV.open(filtered_path, 'w') do |csv_out|
        CSV.foreach(original_path, :quote_char => '"', :col_sep => @csv_separator, :row_sep => :auto) do |row|
          # Skip plural keys but keep regular strings
          if row && row[@keys_column] && @plural_handler.plural_key?(row[@keys_column])
            next
          end
          csv_out << row
        end
      end
      filtered_path
    end

    def plurals_hash
      @plurals_hash || {}
    end

    private

    def generate_plurals_xml
      return "" if plurals_hash.empty?
      
      output = ""
      
      plurals_hash.each do |base_key, plural_entries|
        # Find the language header for the current processing context
        language_header = find_current_language_header
        next unless language_header
        
        # Generate plurals XML
        output += "\n\t<plurals name=\"#{base_key}\">\n"
        
        plural_entries.each do |quantity, row_data|
          value = row_data[language_header]
          next if value.nil? || value.empty?
          
          processed_value = process_value(value, nil)
          comment = row_data['Comments']
          
          if comment && !comment.empty?
            output += "\t\t<!-- #{comment} -->\n"
          end
          
          output += "\t\t<item quantity=\"#{quantity}\">#{processed_value}</item>\n"
        end
        
        output += "\t</plurals>\n"
      end
      
      output
    end

    def find_current_language_header
      return nil unless @headers && @languages
      
      # Find the language being processed (should be one active language per file)
      # Look through all languages to find the one with content
      current_language = nil
      @languages.each do |lang|
        if lang && !lang.content.empty?
          current_language = lang
          break
        end
      end
      
      return nil unless current_language
      
      # Find the header that matches this language's code
      # Try direct matching first, then check each header
      @headers.each do |header|
        next if ['Variables', 'Comments', 'Type'].include?(header)
        
        lang_config = @langs[header]
        
        # Handle both single codes and arrays
        if lang_config.is_a?(Array)
          if lang_config.include?(current_language.code) || lang_config.include?(current_language.code.to_s)
            return header
          end
        else
          if lang_config == current_language.code || lang_config == current_language.code.to_s || 
             lang_config.to_s == current_language.code.to_s
            return header
          end
        end
      end
      
      # Fallback: if no direct match, return first non-system header
      @headers.find { |h| !['Variables', 'Comments', 'Type'].include?(h) }
    end
  end
end
