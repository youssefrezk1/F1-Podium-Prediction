"""Subgraph queries for the list-type templates (the table queries live in templates.py).

Each query uses the same filters, order and cap as its table query, so the drawing shows the
rows listed. Where a row summarises several results, one representative Result is drawn for it.
"""

_FILTERS = """($year_from IS NULL OR s.year >= $year_from)
  AND ($year_to IS NULL OR s.year <= $year_to)
  AND ($circuit_id IS NULL OR c.circuitId = $circuit_id)"""

DRIVER_RESULTS = """
MATCH (d:Driver {driverId: $driver_id})<-[b:BY_DRIVER]-(res:Result)-[f:FOR_RACE]->(race:Race)-[:IN_SEASON]->(s:Season),
      (res)-[fc:FOR_CONSTRUCTOR]->(team:Constructor),
      (race)-[:AT_CIRCUIT]->(c:Circuit)
WHERE """ + _FILTERS + """
  AND ($constructor_id IS NULL OR team.constructorId = $constructor_id)
WITH d, b, res, f, race, fc, team
ORDER BY race.date
LIMIT $limit
RETURN [d, res, race, team] AS nodes, [b, f, fc] AS rels
LIMIT $limit
"""

DRIVER_TEAMS = """
MATCH (d:Driver {driverId: $driver_id})<-[b:BY_DRIVER]-(res:Result)-[fc:FOR_CONSTRUCTOR]->(team:Constructor),
      (res)-[:FOR_RACE]->(race:Race)
WITH d, team, min(race.year) AS firstYear, max(race.year) AS lastYear,
     head(collect({res: res, b: b, fc: fc})) AS one
ORDER BY firstYear, lastYear, team.constructor_name
LIMIT 25
RETURN [d, one.res, team] AS nodes, [one.b, one.fc] AS rels
LIMIT 25
"""

CONSTRUCTOR_DRIVERS = """
MATCH (team:Constructor {constructorId: $constructor_id})<-[fc:FOR_CONSTRUCTOR]-(res:Result)-[b:BY_DRIVER]->(d:Driver),
      (res)-[:FOR_RACE]->(race:Race)
WHERE ($year_from IS NULL OR race.year >= $year_from)
  AND ($year_to IS NULL OR race.year <= $year_to)
WITH team, d, count(DISTINCT race) AS races, head(collect({res: res, b: b, fc: fc})) AS one
ORDER BY races DESC, d.surname
LIMIT 40
RETURN [team, one.res, d] AS nodes, [one.fc, one.b] AS rels
LIMIT 40
"""

CONSTRUCTOR_SPLIT = """
MATCH (team:Constructor {constructorId: $constructor_id})<-[fc:FOR_CONSTRUCTOR]-(res:Result)-[:FOR_RACE]->(race:Race)-[:IN_SEASON]->(s:Season),
      (res)-[b:BY_DRIVER]->(d:Driver),
      (race)-[:AT_CIRCUIT]->(c:Circuit)
WHERE """ + _FILTERS + """
WITH team, d, sum(res.points) AS points, count(DISTINCT race) AS races,
     head(collect({res: res, b: b, fc: fc})) AS one
ORDER BY points DESC, races DESC, d.surname
LIMIT 30
RETURN [team, one.res, d] AS nodes, [one.fc, one.b] AS rels
LIMIT 30
"""

DRIVERS_FOR_BOTH = """
MATCH (a:Constructor {constructorId: $constructor_id})<-[fa:FOR_CONSTRUCTOR]-(ra:Result)-[ba:BY_DRIVER]->(d:Driver)<-[bb:BY_DRIVER]-(rb:Result)-[fb:FOR_CONSTRUCTOR]->(other:Constructor {constructorId: $constructor2_id})
WITH a, other, d, head(collect({ra: ra, fa: fa, ba: ba, rb: rb, fb: fb, bb: bb})) AS one
ORDER BY d.surname, d.forename
LIMIT 80
RETURN [a, one.ra, d, one.rb, other] AS nodes, [one.fa, one.ba, one.bb, one.fb] AS rels
LIMIT 80
"""

RACE_PITSTOPS = """
MATCH (race:Race {raceId: $race_id})<-[f:FOR_RACE]-(p:PitStop)-[b:BY_DRIVER]->(d:Driver)
WITH race, d, collect({p: p, f: f, b: b}) AS items, min(p.lap) AS firstLap
ORDER BY firstLap, d.surname
LIMIT 30
RETURN [race, d] + [i IN items | i.p] AS nodes, [i IN items | i.f] + [i IN items | i.b] AS rels
LIMIT 30
"""

SEASON_WINNERS = """
MATCH (:Season {year: $year})<-[:IN_SEASON]-(race:Race)<-[f:FOR_RACE]-(res:Result)-[b:BY_DRIVER]->(d:Driver),
      (res)-[fc:FOR_CONSTRUCTOR]->(team:Constructor)
WHERE res.position = 1
WITH race, f, res, b, d, fc, team
ORDER BY race.round, d.surname
LIMIT 30
RETURN [race, res, d, team] AS nodes, [f, b, fc] AS rels
LIMIT 30
"""

SEASON_PARTICIPANTS = """
MATCH (:Season {year: $year})<-[:IN_SEASON]-(race:Race)<-[f:FOR_RACE]-(res:Result)-[b:BY_DRIVER]->(d:Driver),
      (res)-[fc:FOR_CONSTRUCTOR]->(team:Constructor)
WITH CASE $kind WHEN 'team' THEN team ELSE d END AS entrant, count(DISTINCT race) AS races,
     head(collect({race: race, res: res, f: f,
                   link: CASE $kind WHEN 'team' THEN fc ELSE b END})) AS one
ORDER BY races DESC, coalesce(entrant.constructor_name, entrant.forename + ' ' + entrant.surname)
LIMIT 120
RETURN [one.race, one.res, entrant] AS nodes, [one.f, one.link] AS rels
LIMIT 120
"""

# Mirrors T_team_changes: choose each driver's primary team per season, then draw one result
# for the old team and one for the new team.
TEAM_CHANGES = """
MATCH (d:Driver)<-[:BY_DRIVER]-(res:Result)-[:FOR_RACE]->(:Race)-[:IN_SEASON]->(s:Season),
      (res)-[:FOR_CONSTRUCTOR]->(t:Constructor)
WHERE s.year IN [$year_from, $year_to]
WITH d, s.year AS year, t, count(res) AS entries
ORDER BY entries DESC, t.constructorId ASC
WITH d, year, head(collect(t)) AS primary
ORDER BY year
WITH d, collect(primary) AS teams
WHERE size(teams) = 2 AND teams[0].constructorId <> teams[1].constructorId
WITH d, teams
ORDER BY d.surname, d.forename
LIMIT 60
UNWIND [{team: teams[0], year: $year_from}, {team: teams[1], year: $year_to}] AS side
WITH d, side.team AS team, side.year AS year
MATCH (d)<-[b:BY_DRIVER]-(res:Result)-[fc:FOR_CONSTRUCTOR]->(team),
      (res)-[:FOR_RACE]->(:Race)-[:IN_SEASON]->(:Season {year: year})
WITH d, team, year, head(collect({res: res, b: b, fc: fc})) AS one
RETURN [d, one.res, team] AS nodes, [one.b, one.fc] AS rels
LIMIT 120
"""

_ISSUE_MATCH = """
MATCH (res:Result)-[b:BY_DRIVER]->(d:Driver), (res)-[fc:FOR_CONSTRUCTOR]->(team:Constructor),
      (res)-[hs:HAS_STATUS]->(st:Status), (res)-[f:FOR_RACE]->(race:Race)-[:IN_SEASON]->(s:Season),
      (race)-[:AT_CIRCUIT]->(c:Circuit)
WHERE ($driver_id IS NULL OR d.driverId = $driver_id)
  AND ($constructor_id IS NULL OR team.constructorId = $constructor_id)
  AND ($circuit_id IS NULL OR c.circuitId = $circuit_id)
  AND ($race_id IS NULL OR race.raceId = $race_id)
  AND ($year_from IS NULL OR s.year >= $year_from)
  AND ($year_to IS NULL OR s.year <= $year_to)
  AND st.status IN $issue_statuses
  AND ($issue_outcome IS NULL OR res.positionText = $issue_outcome)
WITH res, b, d, fc, team, hs, st, f, race, s
"""
_ISSUE_ELEMENTS = """
LIMIT $limit
RETURN [res, d, team, st, race] AS nodes, [b, fc, hs, f] AS rels
LIMIT $limit
"""

ISSUE_EVENT = _ISSUE_MATCH + (
    "ORDER BY d.forename + ' ' + d.surname, team.constructor_name, st.status, res.positionText"
) + _ISSUE_ELEMENTS

ISSUE_EVENTS = _ISSUE_MATCH + (
    "ORDER BY s.year DESC, race.name, d.forename + ' ' + d.surname, team.constructor_name,"
    " st.status, res.positionText"
) + _ISSUE_ELEMENTS

BY_TEMPLATE = {
    "T_driver_results_list": DRIVER_RESULTS,
    "T_driver_teams": DRIVER_TEAMS,
    "T_constructor_drivers": CONSTRUCTOR_DRIVERS,
    "T_constructor_points_split": CONSTRUCTOR_SPLIT,
    "T_drivers_for_both": DRIVERS_FOR_BOTH,
    "T_race_pitstops": RACE_PITSTOPS,
    "T_season_winners": SEASON_WINNERS,
    "T_season_participants": SEASON_PARTICIPANTS,
    "T_team_changes": TEAM_CHANGES,
    "T_issue_event": ISSUE_EVENT,
    "T_issue_events": ISSUE_EVENTS,
}
