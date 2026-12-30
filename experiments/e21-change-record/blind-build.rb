# Change records in log.md: check each concept's history and trace a cause.
# Usage: ruby record.rb <cases.json>
require 'json'
require 'date'
require 'set'

KEYS = %w[id at by how why before after].freeze
HOWS = %w[typed copied computed written merged].freeze
ITEM = /\A[ \t]*(?:[-*+]|\d{1,9}[.)])(?:[ \t]+|\z)/

# The log's entries (list items with their continuation lines), in file order.
def entries(log)
  out = []
  cur = nil
  fence = nil
  blank = false
  log.each_line do |raw|
    line = raw.chomp
    if fence
      fence = nil if line =~ /\A\s*#{fence[0]}{#{fence.size},}\s*\z/
      next
    end
    if line =~ /\A\s*(`{3,}(?=[^`]*\z)|~{3,})/
      fence = $1
      cur = nil
    elsif line.strip.empty?
      blank = true
      next
    elsif line =~ /\A {0,3}\#{1,6}(\s|\z)/
      cur = nil
    elsif (m = ITEM.match(line))
      cur = [m.post_match]
      out << cur
    elsif cur && (!blank || line.start_with?(' ', "\t"))
      cur << line.strip
    else
      cur = nil
    end
    blank = false
  end
  out.map { |e| e.join("\n").rstrip }
end

# Content of the code span that ends the text, or nil.
def final_code_span(text)
  return nil unless text.end_with?('`')
  runs = []
  text.scan(/`+/) { runs << [$~.begin(0), $~.end(0)] }
  i = 0
  while i < runs.size
    s, e = runs[i]
    # a backslash outside a code span escapes the first backtick
    s += 1 if text[0...s][/\\*\z/].size.odd?
    len = e - s
    j = len > 0 && ((i + 1)...runs.size).find { |k| runs[k][1] - runs[k][0] == len }
    if j
      if runs[j][1] == text.size
        body = text[e...runs[j][0]].tr("\n", ' ')
        body = body[1...-1] if body.start_with?(' ') && body.end_with?(' ') && !body.strip.empty?
        return body
      end
      i = j + 1
    else
      i += 1
    end
  end
  nil
end

# The instant of a date-time with an offset, as a comparable number, or nil.
def instant(s)
  m = /\A(\d{4})-(\d\d)-(\d\d)[Tt](\d\d):(\d\d)(?::(\d\d)(?:\.(\d+))?)?(?:[Zz]|([+-])(\d\d):?(\d\d))\z/.match(s)
  return nil unless m
  y, mo, d, h, mi, sec = (1..6).map { |i| m[i].to_i }
  return nil unless Date.valid_date?(y, mo, d) && h < 24 && mi < 60 && sec <= 60 && m[9].to_i < 24 && m[10].to_i < 60
  t = Date.new(y, mo, d, Date::GREGORIAN).jd * 86_400 + h * 3600 + mi * 60 + sec
  t -= (m[8] == '-' ? -1 : 1) * (m[9].to_i * 3600 + m[10].to_i * 60) if m[8]
  m[7] ? t + Rational(m[7].to_i, 10**m[7].size) : t
end

def read_record(entry)
  body = final_code_span(entry)
  return nil unless body
  r = JSON.parse(body)
  return nil unless r.is_a?(Hash) && KEYS.all? { |k| r.key?(k) }
  return nil unless %w[id at by how].all? { |k| r[k].is_a?(String) }
  return nil unless HOWS.include?(r['how'])
  return nil unless r['why'].is_a?(Array) && r['why'].all? { |w| w.is_a?(String) }
  return nil unless %w[before after].all? { |k| r[k].nil? || r[k].is_a?(String) }
  t = instant(r['at'])
  t && r.merge('t' => t)
rescue JSON::ParserError
  nil
end

def run(c)
  read = entries(c['log']).map { |e| read_record(e) }.compact
  # oldest first; on equal times the one lower in the file is older
  records = read.each_with_index.sort_by { |r, i| [r['t'], -i] }.map(&:first)
  by_id = records.group_by { |r| r['id'] }
  now = c['now']

  check = {}
  (now.keys | by_id.keys).each do |id|
    rs = by_id[id]
    check[id] =
      if !rs then 'none'
      elsif !rs.first['before'].nil? then 'late'
      elsif rs.each_cons(2).any? { |a, b| b['before'] != a['after'] } then 'gap'
      elsif rs.last['after'] != now[id] then 'stale'
      else 'ok'
      end
  end

  cause = c['cause']
  touched = {}                            # id => is its latest version touched
  clean = Hash.new { |h, k| h[k] = Set.new } # id => afters of untouched versions
  caused = []
  records.each do |r|
    id = r['id']
    hit = r['why'].any? { |w| w == cause || touched[w] }
    caused << [id, r['at']] if hit
    t = (hit || touched[id] || false) && !clean[id].include?(r['after'])
    clean[id] << r['after'] unless t
    touched[id] = t
  end

  { 'records' => records.size, 'check' => check, 'caused' => caused,
    'touched' => touched.select { |_, v| v }.keys.sort }
end

cases = JSON.parse(File.read(ARGV.fetch(0), encoding: 'UTF-8'))
puts JSON.generate(cases.map { |c| run(c) })
