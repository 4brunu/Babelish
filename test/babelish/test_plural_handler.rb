require 'test_helper'

class TestPluralHandler < Test::Unit::TestCase
  
  def setup
    @handler = Babelish::PluralHandler.new
  end
  
  def test_detect_plurals_with_plural_keys
    csv_data = [
      {'Variables' => 'app_title', 'English' => 'My App'},
      {'Variables' => 'message_count.one', 'English' => '%d message'},
      {'Variables' => 'message_count.other', 'English' => '%d messages'},
      {'Variables' => 'settings', 'English' => 'Settings'}
    ]
    
    plurals, regular_strings = @handler.detect_plurals(csv_data)
    
    assert_equal 1, plurals.size
    assert plurals.key?('message_count')
    assert_equal 2, plurals['message_count'].size
    assert plurals['message_count'].key?('one')
    assert plurals['message_count'].key?('other')
    
    assert_equal 2, regular_strings.size
    assert_equal 'app_title', regular_strings[0]['Variables']
    assert_equal 'settings', regular_strings[1]['Variables']
  end
  
  def test_plural_key_detection
    assert @handler.plural_key?('message_count.one')
    assert @handler.plural_key?('items.zero')
    assert @handler.plural_key?('files.many')
    assert !@handler.plural_key?('regular_key')
    assert !@handler.plural_key?('message_count.invalid')
  end
  
  def test_parse_plural_key
    base, quantity = @handler.parse_plural_key('message_count.one')
    assert_equal 'message_count', base
    assert_equal 'one', quantity
    
    base, quantity = @handler.parse_plural_key('items_remaining.zero')
    assert_equal 'items_remaining', base
    assert_equal 'zero', quantity
  end
  
  def test_required_quantities_for_language
    # English should require 'one' and 'other'
    quantities = @handler.required_quantities_for_language('en')
    assert quantities.include?('one')
    assert quantities.include?('other')
    
    # Test fallback for unknown language defaults to ['other']
    quantities = @handler.required_quantities_for_language('unknown')
    assert quantities.include?('other')
  end
  
  def test_validate_plural_completeness
    plural_group = {
      'one' => {'Variables' => 'test.one'},
      'other' => {'Variables' => 'test.other'}
    }
    
    result = @handler.validate_plural_completeness(plural_group, 'en')
    assert result[:valid]
    assert_empty result[:missing]
    assert_empty result[:extra]
  end
  
  def test_auto_fill_missing_quantities
    plural_group = {
      'other' => {'Variables' => 'test.other', 'English' => 'test'}
    }
    
    filled = @handler.auto_fill_missing_quantities(plural_group, 'en')
    assert filled.key?('one')
    assert_equal 'test.one', filled['one']['Variables']
  end
  
  def test_validate_format_consistency
    plural_group = {
      'one' => {'English' => '%d item', 'French' => '%d élément'},
      'other' => {'English' => '%d items', 'French' => '%d éléments'}
    }
    
    inconsistent = @handler.validate_format_consistency(plural_group)
    assert_empty inconsistent
    
    # Test with inconsistent formats
    plural_group['other']['French'] = 'éléments' # Missing %d
    inconsistent = @handler.validate_format_consistency(plural_group)
    assert_equal 1, inconsistent.size
  end
end