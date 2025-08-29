require 'test_helper'

class TestCSV2StringsPlurals < Test::Unit::TestCase
  
  def test_converting_csv_with_plurals_to_strings_and_stringsdict
    csv_file = "test/data/test_plurals.csv"
    converter = Babelish::CSV2Strings.new(csv_file, 
      {'English' => 'en'}, 
      :plurals_support => true)
    converter.convert
    
    # Check that regular strings file was created
    assert File.exist?("en.lproj/Localizable.strings"), "Regular strings file should be created"
    
    # Check that stringsdict file was created for plurals
    assert File.exist?("en.lproj/Localizable.stringsdict"), "Stringsdict file should be created"
    
    # Verify stringsdict content
    stringsdict_content = File.read("en.lproj/Localizable.stringsdict")
    assert stringsdict_content.include?("message_count"), "Should contain message_count plural"
    assert stringsdict_content.include?("NSStringPluralRuleType"), "Should be plural rule type"
    assert stringsdict_content.include?("%d message"), "Should contain singular form"
    assert stringsdict_content.include?("%d messages"), "Should contain plural form"
    
    # Verify regular strings content excludes plurals
    strings_content = File.read("en.lproj/Localizable.strings")
    assert strings_content.include?("app_title"), "Should contain regular strings"
    assert !strings_content.include?("message_count"), "Should not contain plural keys"
    
    # Clean up
    system("rm -rf en.lproj/")
  end
  
  def test_converting_csv_with_plurals_multiple_languages
    csv_file = "test/data/test_plurals.csv"
    converter = Babelish::CSV2Strings.new(csv_file,
      {'English' => 'en', 'French' => 'fr', 'Spanish' => 'es'},
      :plurals_support => true)
    converter.convert
    
    # Check that files were created for all languages
    assert File.exist?("en.lproj/Localizable.strings"), "English strings should exist"
    assert File.exist?("en.lproj/Localizable.stringsdict"), "English stringsdict should exist"
    assert File.exist?("fr.lproj/Localizable.strings"), "French strings should exist"
    assert File.exist?("fr.lproj/Localizable.stringsdict"), "French stringsdict should exist"
    assert File.exist?("es.lproj/Localizable.strings"), "Spanish strings should exist"
    assert File.exist?("es.lproj/Localizable.stringsdict"), "Spanish stringsdict should exist"
    
    # Verify French stringsdict contains French translations
    fr_stringsdict = File.read("fr.lproj/Localizable.stringsdict")
    assert fr_stringsdict.include?("message"), "Should contain French singular"
    assert fr_stringsdict.include?("messages"), "Should contain French plural"
    assert fr_stringsdict.include?("élément"), "Should contain French item singular"
    assert fr_stringsdict.include?("éléments"), "Should contain French item plural"
    
    # Clean up
    system("rm -rf *.lproj/")
  end
  
  def test_fallback_to_regular_conversion_without_plurals_support
    csv_file = "test/data/test_plurals.csv"
    converter = Babelish::CSV2Strings.new(csv_file, 
      {'English' => 'en'}, 
      :plurals_support => false)
    converter.convert
    
    # Should create regular strings file but no stringsdict
    assert File.exist?("en.lproj/Localizable.strings"), "Regular strings file should be created"
    assert !File.exist?("en.lproj/Localizable.stringsdict"), "Stringsdict should not be created"
    
    # Regular strings should contain all entries including plural keys
    strings_content = File.read("en.lproj/Localizable.strings")
    assert strings_content.include?("app_title"), "Should contain regular strings"
    assert strings_content.include?("message_count.one"), "Should contain plural keys as regular keys"
    assert strings_content.include?("message_count.other"), "Should contain plural keys as regular keys"
    
    # Clean up
    system("rm -rf en.lproj/")
  end
  
  def test_stringsdict_xml_format_validation
    csv_file = "test/data/test_plurals.csv"
    converter = Babelish::CSV2Strings.new(csv_file, 
      {'English' => 'en'}, 
      :plurals_support => true)
    converter.convert
    
    # Verify XML structure is valid
    stringsdict_content = File.read("en.lproj/Localizable.stringsdict")
    
    # Should start with XML declaration
    assert stringsdict_content.start_with?("<?xml"), "Should be valid XML"
    
    # Should contain proper plist structure
    assert stringsdict_content.include?("<plist version='1.0'>"), "Should have plist declaration"
    assert stringsdict_content.include?("NSStringLocalizedFormatKey"), "Should have format key"
    assert stringsdict_content.include?("NSStringFormatSpecTypeKey"), "Should have spec type key"
    assert stringsdict_content.include?("NSStringFormatValueTypeKey"), "Should have value type key"
    
    # Clean up
    system("rm -rf en.lproj/")
  end
end