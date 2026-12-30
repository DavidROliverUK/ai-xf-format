# frozen_string_literal: true
# Trust does not rise through derivation (PROPOSED-RULE.md over SPEC 7.1).
# Usage: ruby rule.rb <bundles.json>
require 'json'
require 'date'
require 'set'

# null, empty string and empty list are the same as an absent key (SPEC 11.1)
def present?(v)
  !(v.nil? || v == '' || v == [])
end

def list(v)
  return [] unless present?(v)
  v.is_a?(Array) ? v : [v]
end

TIME_RE = /\A(\d{4})-(\d\d)-(\d\d)(?:[Tt ](\d\d):(\d\d):(\d\d)(\.\d+)?([Zz]|[+-]\d\d:\d\d))?\z/

# RFC 3339 with offset, or date only. Returns seconds (Rational) or nil.
def instant(v)
  m = v.is_a?(String) && TIME_RE.match(v)
  return nil unless m
  y, mo, d = m[1].to_i, m[2].to_i, m[3].to_i
  return nil unless Date.valid_date?(y, mo, d)
  h, mi, s = m[4].to_i, m[5].to_i, m[6].to_i
  return nil if h > 23 || mi > 59 || s > 60
  t = (Date.new(y, mo, d).jd - 2_440_588) * 86_400 + h * 3600 + mi * 60 + s
  t += Rational("0#{m[7]}") if m[7]
  if m[8] && m[8].upcase != 'Z'
    oh, om = m[8][1..-1].split(':').map(&:to_i)
    return nil if oh > 23 || om > 59
    t -= (m[8][0] == '+' ? 1 : -1) * (oh * 3600 + om * 60)
  end
  t.to_r
end

class Bundle
  def initialize(data)
    @now = instant(data['now']) or raise "invalid now: #{data['now'].inspect}"
    @notes = {}
    (data['notes'] || {}).each { |id, fm| @notes[id] = fm || {} }
    @aliases = {}
    @notes.each { |id, fm| list(fm['aliases']).each { |a| @aliases[a.to_s] = id } }
    @links = {}
    @notes.each do |id, fm|
      @links[id] = list(fm['links']).select { |l| l.is_a?(Hash) && present?(l['rel']) && present?(l['to']) }
    end
  end

  # ids win over aliases
  def resolve(ref)
    ref = ref.to_s
    @notes.key?(ref) ? ref : @aliases[ref]
  end

  # Follow merged-into (the first such link) to a concept that was not merged.
  # nil when the chain leads nowhere or round in a circle.
  def follow(ref)
    id = resolve(ref)
    seen = Set.new
    while id
      return nil unless seen.add?(id)
      merge = @links[id].find { |l| l['rel'] == 'merged-into' }
      return id unless merge
      id = resolve(merge['to'])
    end
    nil
  end

  # Targets of the concept's own derived-from links; nil stands for "cannot be found".
  def basis_of(id)
    @links[id].select { |l| l['rel'] == 'derived-from' }
              .map { |l| follow(l['to']) }
              .reject { |t| t == id }
              .uniq
  end

  # [present?, instant or nil]; legacy `timestamp` is a fallback for generated.at
  def generated(id)
    fm = @notes[id]
    g = fm['generated']
    legacy = fm['timestamp']
    if present?(g)
      at = g.is_a?(Hash) ? g['at'] : nil
      at = legacy unless present?(at)
      [true, instant(at)]
    elsif present?(legacy)
      [true, instant(legacy)]
    else
      [false, nil]
    end
  end

  # Verification events as [human?, instant or nil (undated legacy event)]
  def events(id)
    fm = @notes[id]
    out = []
    list(fm['verified']).each do |e|
      next unless e.is_a?(Hash) && present?(e['by']) && present?(e['at'])
      at = instant(e['at'])
      next unless at # an unreadable `at` counts as missing
      out << [e['by'].to_s.start_with?('human:'), at]
    end
    prov = fm['provenance']
    if !present?(fm['verified']) && prov.is_a?(Hash) && prov['verified'] == true
      out << [false, instant(prov['reviewed'])]
    end
    out
  end

  # Steps 1: current events, then drop those older than the direct basis
  def surviving_events(id, basis)
    floors = []
    ([id] + basis.compact).each do |n|
      has, at = generated(n)
      next unless has
      return [] unless at
      floors << at
    end
    floor = floors.max
    events(id).select { |_, at| floor.nil? || (at && at >= floor) }
  end

  # Is this concept, by its own state, a reason to check again?
  def troubled?(id, contested)
    fm = @notes[id]
    return true if fm['status'] == 'deprecated' || contested.include?(id)
    stale = fm['stale_after']
    if present?(stale)
      at = instant(stale)
      return at.nil? || @now >= at
    end
    prov = fm['provenance']
    prov.is_a?(Hash) && prov['freshness'] == 'stale'
  end

  def contested
    set = Set.new
    @links.each do |id, links|
      links.each do |l|
        next unless l['rel'] == 'contradicts' && l['state'] != 'resolved'
        set << id
        other = resolve(l['to'])
        set << other if other
      end
    end
    set
  end

  def evaluate
    basis = {}
    @notes.each_key { |id| basis[id] = basis_of(id) }

    # Least fixed point: nothing in a loop rises unless step 2 cuts the loop.
    tier = {}
    waiting = {}
    dependants = Hash.new { |h, k| h[k] = [] }
    ready = []
    @notes.each_key do |id|
      ev = surviving_events(id, basis[id])
      if ev.any? { |human, _| human }
        tier[id] = 'human-reviewed'
        ready << id
      else
        tier[id] = 'unverified'
        next if ev.empty? || basis[id].include?(nil)
        waiting[id] = basis[id].size
        basis[id].each { |b| dependants[b] << id }
        if basis[id].empty?
          tier[id] = 'machine-confirmed'
          ready << id
        end
      end
    end
    until ready.empty?
      dependants.fetch(ready.pop, []).each do |d|
        waiting[d] -= 1
        next unless waiting[d].zero?
        tier[d] = 'machine-confirmed'
        ready << d
      end
    end

    bad = contested
    troubled = {}
    @notes.each_key { |id| troubled[id] = troubled?(id, bad) }

    result = {}
    @notes.each_key do |id|
      again = false
      seen = Set[id] # the concept's own state is never a reason
      stack = [id]
      until again || stack.empty?
        basis[stack.pop].each do |b|
          if b.nil? || (b != id && troubled[b])
            again = true
            break
          end
          stack << b if seen.add?(b)
        end
      end
      result[id] = { 'tier' => tier[id], 'again' => again }
    end
    result
  end
end

abort 'usage: ruby rule.rb <bundles.json>' unless ARGV.size == 1
input = JSON.parse(File.read(ARGV[0], encoding: 'UTF-8'))
puts JSON.generate(input.map { |b| Bundle.new(b).evaluate })
