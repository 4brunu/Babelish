require 'test_helper'

class TestCSV2AndroidPlurals < Test::Unit::TestCase
  
  def test_converting_csv_with_plurals_to_android_xml
    csv_file = "test/data/test_plurals.csv"
    converter = Babelish::CSV2Android.new(csv_file, 
      {'English' => 'en'}, 
      :plurals_support => true)
    converter.convert
    
    assert File.exist?("values-en/strings.xml"), "Android XML file should be created"
    
    # Verify XML content includes both regular strings and plurals
    xml_content = File.read("values-en/strings.xml")
    
    # Should contain regular strings
    assert xml_content.include?("<string name=\"app_title\">My App</string>"), "Should contain regular strings"
    assert xml_content.include?("<string name=\"settings_title\">Settings</string>"), "Should contain regular strings"
    
    # Should contain plurals XML
    assert xml_content.include?("<plurals name=\"message_count\">"), "Should contain plurals declaration"
    assert xml_content.include?("<item quantity=\"one\">%d message</item>"), "Should contain singular form"
    assert xml_content.include?("<item quantity=\"other\">%d messages</item>"), "Should contain plural form"
    
    assert xml_content.include?("<plurals name=\"items_remaining\">"), "Should contain items plurals"
    assert xml_content.include?("<item quantity=\"zero\">No items left</item>"), "Should contain zero form"
    
    # Clean up
    system("rm -rf values-en/")
  end
  
  def test_converting_csv_with_plurals_multiple_languages
    csv_file = "test/data/test_plurals.csv"
    converter = Babelish::CSV2Android.new(csv_file,
      {'English' => 'en', 'French' => 'fr', 'Spanish' => 'es'},
      :plurals_support => true)
    converter.convert
    
    # Check that XML files were created for all languages
    assert File.exist?("values-en/strings.xml"), "English XML should exist"
    assert File.exist?("values-fr/strings.xml"), "French XML should exist" 
    assert File.exist?("values-es/strings.xml"), "Spanish XML should exist"
    
    # Verify French XML contains French translations
    fr_xml = File.read("values-fr/strings.xml")
    assert fr_xml.include?("<string name=\"app_title\">Mon App</string>"), "Should contain French regular strings"
    assert fr_xml.include?("<plurals name=\"message_count\">"), "Should contain plurals"
    assert fr_xml.include?("<item quantity=\"one\">%d message</item>"), "Should contain French singular"
    assert fr_xml.include?("<item quantity=\"other\">%d messages</item>"), "Should contain French plural"
    assert fr_xml.include?("élément"), "Should contain French words"
    
    # Clean up
    system("rm -rf values-*/")
  end
  
  def test_fallback_to_regular_conversion_without_plurals_support
    csv_file = "test/data/test_plurals.csv"
    converter = Babelish::CSV2Android.new(csv_file, 
      {'English' => 'en'}, 
      :plurals_support => false)
    converter.convert
    
    # Should create XML file
    assert File.exist?("values-en/strings.xml"), "XML file should be created"
    
    # XML should contain all entries as regular strings (no plurals XML)
    xml_content = File.read("values-en/strings.xml")
    assert xml_content.include?("<string name=\"app_title\">My App</string>"), "Should contain regular strings"
    assert xml_content.include?("<string name=\"message_count.one\">%d message</string>"), "Should contain plural keys as regular strings"
    assert xml_content.include?("<string name=\"message_count.other\">%d messages</string>"), "Should contain plural keys as regular strings"
    assert !xml_content.include?("<plurals"), "Should not contain plurals XML"
    
    # Clean up
    system("rm -rf values-en/")
  end
  
  def test_android_xml_format_validation
    csv_file = "test/data/test_plurals.csv"
    converter = Babelish::CSV2Android.new(csv_file, 
      {'English' => 'en'}, 
      :plurals_support => true)
    converter.convert
    
    # Verify XML structure is valid
    xml_content = File.read("values-en/strings.xml")
    
    # Should be proper XML with resources root
    assert xml_content.include?("<?xml version=\"1.0\" encoding=\"utf-8\"?>"), "Should have XML declaration"
    assert xml_content.include?("<resources>"), "Should have resources root"
    assert xml_content.include?("</resources>"), "Should close resources"
    assert xml_content.include?("</plurals>"), "Should close plurals tags"
    
    # Should properly handle special characters and format strings
    assert xml_content.include?("%d"), "Should preserve format specifiers"
    
    # Clean up
    system("rm -rf values-en/")
  end
end