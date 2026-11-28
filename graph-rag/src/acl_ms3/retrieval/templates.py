"""Parameterised Cypher templates. The LLM never writes Cypher; user text is never formatted in.

Every template returns named columns and ends with LIMIT. Optional filters use
`$x IS NULL OR ...`, so every parameter is always supplied.
"""
from dataclasses import dataclass, field

NOT_A_START = ["Did not qualify", "Did not prequalify", "Withdrew"]  # MS2 query 4 rule
GP_POINTS = "Points are Grand Prix points only: sprint points are not in the knowledge graph."


@dataclass(frozen=True)
class Template:
    id: str
    intent: str
    cypher: str
    required: tuple[str, ...] = ()
    optional: tuple[str, ...] = ()
    defaults: dict = field(default_factory=dict)
    scope: str = ""
    graph_cypher: str | None = None  # returns Neo4j elements for the subgraph view

    def params(self, slots: dict) -> dict:
        """Exactly the parameters this template declares; absent optional slots become null."""
        missing = [s for s in self.required if slots.get(s) is None]
        if missing:
            raise ValueError(f"{self.id} is missing {missing}")
        out = {s: slots[s] for s in self.required}
        for s in self.optional:
            value = slots.get(s)
            out[s] = self.defaults.get(s) if value is None else value
        for s, value in self.defaults.items():
            out.setdefault(s, value)
        return out


DRIVER_STATS = Template(
    id="T_driver_stats", intent="driver_stats",
    required=("driver_id",),
    optional=("year_from", "year_to", "circuit_id", "constructor_id"),
    defaults={"not_started": NOT_A_START},
    scope=GP_POINTS + " A start excludes 'Did not qualify', 'Did not prequalify' and 'Withdrew'."
          " Summed points are not official championship standings.",
    cypher="""
MATCH (d:Driver {driverId: $driver_id})<-[:BY_DRIVER]-(res:Result)-[:FOR_RACE]->(race:Race)-[:IN_SEASON]->(s:Season),
      (res)-[:HAS_STATUS]->(st:Status),
      (res)-[:FOR_CONSTRUCTOR]->(team:Constructor),
      (race)-[:AT_CIRCUIT]->(c:Circuit)
WHERE ($year_from IS NULL OR s.year >= $year_from)
  AND ($year_to IS NULL OR s.year <= $year_to)
  AND ($circuit_id IS NULL OR c.circuitId = $circuit_id)
  AND ($constructor_id IS NULL OR team.constructorId = $constructor_id)
RETURN d.forename + ' ' + d.surname AS Driver,
       count(DISTINCT race) AS Entries,
       count(DISTINCT CASE WHEN NOT st.status IN $not_started THEN race END) AS Starts,
       count(DISTINCT CASE WHEN res.position = 1 THEN race END) AS Wins,
       count(DISTINCT CASE WHEN res.position <= 3 THEN race END) AS Podiums,
       sum(res.points) AS Points,
       round(avg(res.positionOrder), 2) AS Average_Finishing_Order,
       min(res.position) AS Best_Finish,
       min(s.year) AS First_Season_Counted,
       max(s.year) AS Last_Season_Counted
LIMIT 1
""")

CONSTRUCTOR_STATS = Template(
    id="T_constructor_stats", intent="constructor_stats",
    required=("constructor_id",),
    optional=("year_from", "year_to", "circuit_id"),
    scope=GP_POINTS + " Summed points are not official standings (before 1979 only a team's best car"
          " scored). Classified means status 'Finished' or starting with '+'. Podiums count each car.",
    cypher="""
MATCH (team:Constructor {constructorId: $constructor_id})<-[:FOR_CONSTRUCTOR]-(res:Result)-[:FOR_RACE]->(race:Race)-[:IN_SEASON]->(s:Season),
      (res)-[:HAS_STATUS]->(st:Status),
      (race)-[:AT_CIRCUIT]->(c:Circuit)
WHERE ($year_from IS NULL OR s.year >= $year_from)
  AND ($year_to IS NULL OR s.year <= $year_to)
  AND ($circuit_id IS NULL OR c.circuitId = $circuit_id)
WITH team, count(res) AS entries, count(DISTINCT race) AS races,
     count(DISTINCT CASE WHEN res.position = 1 THEN race END) AS wins,
     count(CASE WHEN res.position <= 3 THEN 1 END) AS podiums,
     sum(res.points) AS points,
     count(CASE WHEN st.status = 'Finished' OR st.status STARTS WITH '+' THEN 1 END) AS classified,
     min(s.year) AS firstYear, max(s.year) AS lastYear
RETURN team.constructor_name AS Constructor, races AS Races, entries AS Car_Entries,
       wins AS Wins, podiums AS Podium_Finishes, points AS Points, classified AS Classified,
       round(toFloat(classified) / entries, 4) AS Classified_Finish_Rate,
       firstYear AS First_Season_Counted, lastYear AS Last_Season_Counted
LIMIT 1
""")

H2H_TEAMMATES = Template(
    id="T_h2h_teammates", intent="head_to_head",
    required=("driver_id", "driver2_id"),
    optional=("constructor_id", "year_from", "year_to"),
    scope="Only races where both drove for the same constructor. 'Ahead' compares positionOrder"
          " (best entry per race if a car was shared). " + GP_POINTS,
    cypher="""
MATCH (d1:Driver {driverId: $driver_id})<-[:BY_DRIVER]-(a:Result)-[:FOR_RACE]->(race:Race),
      (d2:Driver {driverId: $driver2_id})<-[:BY_DRIVER]-(b:Result)-[:FOR_RACE]->(race),
      (a)-[:FOR_CONSTRUCTOR]->(team:Constructor)<-[:FOR_CONSTRUCTOR]-(b),
      (race)-[:IN_SEASON]->(s:Season)
WHERE ($constructor_id IS NULL OR team.constructorId = $constructor_id)
  AND ($year_from IS NULL OR s.year >= $year_from)
  AND ($year_to IS NULL OR s.year <= $year_to)
WITH d1, d2, team, race, s.year AS year, collect(DISTINCT a) AS aRows, collect(DISTINCT b) AS bRows
WITH d1, d2, team, race, year,
     reduce(m = 999, x IN aRows | CASE WHEN x.positionOrder < m THEN x.positionOrder ELSE m END) AS order1,
     reduce(m = 999, x IN bRows | CASE WHEN x.positionOrder < m THEN x.positionOrder ELSE m END) AS order2,
     reduce(p = 0.0, x IN aRows | p + x.points) AS points1,
     reduce(p = 0.0, x IN bRows | p + x.points) AS points2,
     size([x IN aRows WHERE x.position = 1]) > 0 AS win1,
     size([x IN bRows WHERE x.position = 1]) > 0 AS win2,
     size([x IN aRows WHERE x.position <= 3]) > 0 AS podium1,
     size([x IN bRows WHERE x.position <= 3]) > 0 AS podium2
RETURN team.constructor_name AS Constructor,
       d1.forename + ' ' + d1.surname AS Driver_1,
       d2.forename + ' ' + d2.surname AS Driver_2,
       count(race) AS Shared_Races,
       count(CASE WHEN order1 < order2 THEN 1 END) AS Driver_1_Ahead,
       count(CASE WHEN order2 < order1 THEN 1 END) AS Driver_2_Ahead,
       sum(points1) AS Driver_1_Points, sum(points2) AS Driver_2_Points,
       count(CASE WHEN win1 THEN 1 END) AS Driver_1_Wins,
       count(CASE WHEN win2 THEN 1 END) AS Driver_2_Wins,
       count(CASE WHEN podium1 THEN 1 END) AS Driver_1_Podiums,
       count(CASE WHEN podium2 THEN 1 END) AS Driver_2_Podiums,
       min(year) AS First_Season, max(year) AS Last_Season
ORDER BY Shared_Races DESC, Constructor
LIMIT 10
""")

RACE_CLASSIFICATION = Template(
    id="T_race_classification", intent="race_result",
    required=("race_id",), optional=("limit",), defaults={"limit": 10},
    scope="Grand Prix classification in finishing order, limited to the top rows shown. " + GP_POINTS,
    cypher="""
MATCH (race:Race {raceId: $race_id})<-[:FOR_RACE]-(res:Result)-[:BY_DRIVER]->(d:Driver),
      (res)-[:FOR_CONSTRUCTOR]->(team:Constructor),
      (res)-[:HAS_STATUS]->(st:Status)
RETURN race.name AS Race, race.year AS Year, toString(race.date) AS Date,
       res.positionOrder AS Finishing_Order, res.positionText AS Position,
       d.forename + ' ' + d.surname AS Driver, team.constructor_name AS Constructor,
       res.grid AS Grid, res.points AS Points, st.status AS Status
ORDER BY res.positionOrder
LIMIT $limit
""",
    graph_cypher="""
MATCH (race:Race {raceId: $race_id})<-[f:FOR_RACE]-(res:Result)-[b:BY_DRIVER]->(d:Driver),
      (res)-[fc:FOR_CONSTRUCTOR]->(team:Constructor)
WITH race, f, res, b, d, fc, team
ORDER BY res.positionOrder
LIMIT $limit
RETURN [race, res, d, team] AS nodes, [f, b, fc] AS rels
LIMIT $limit
""")

CIRCUIT_PROFILE = Template(
    id="T_circuit_profile", intent="circuit_info",
    required=("circuit_id",),
    scope="Race counts cover the Grands Prix in the knowledge graph.",
    cypher="""
MATCH (c:Circuit {circuitId: $circuit_id})
OPTIONAL MATCH (c)<-[:AT_CIRCUIT]-(race:Race)
RETURN c.circuit_name AS Circuit, c.circuit_loc AS Location, c.circuit_country AS Country,
       c.lat AS Latitude, c.lng AS Longitude, c.alt AS Altitude_m,
       count(race) AS Races_Held, min(race.year) AS First_Year, max(race.year) AS Last_Year
LIMIT 1
""")

RACE_GRID_GAINS = Template(
    id="T_race_grid_gains", intent="qualifying_grid",
    required=("race_id",),
    scope="Places gained = grid slot minus finishing order. Excludes grid 0 (no numbered slot,"
          " e.g. pit-lane start) and drivers without an official finishing position.",
    cypher="""
MATCH (race:Race {raceId: $race_id})<-[:FOR_RACE]-(res:Result)-[:BY_DRIVER]->(d:Driver),
      (res)-[:FOR_CONSTRUCTOR]->(team:Constructor)
WHERE res.grid > 0 AND res.position IS NOT NULL AND res.grid > res.positionOrder
RETURN race.name AS Race, race.year AS Year, d.forename + ' ' + d.surname AS Driver,
       team.constructor_name AS Constructor, res.grid AS Grid,
       res.positionOrder AS Finish, res.grid - res.positionOrder AS Places_Gained
ORDER BY Places_Gained DESC, Finish
LIMIT 5
""",
    graph_cypher="""
MATCH (race:Race {raceId: $race_id})<-[f:FOR_RACE]-(res:Result)-[b:BY_DRIVER]->(d:Driver),
      (res)-[fc:FOR_CONSTRUCTOR]->(team:Constructor)
WHERE res.grid > 0 AND res.position IS NOT NULL AND res.grid > res.positionOrder
WITH race, f, res, b, d, fc, team
ORDER BY res.grid - res.positionOrder DESC, res.positionOrder
LIMIT 5
RETURN [race, res, d, team] AS nodes, [f, b, fc] AS rels
LIMIT 5
""")

PITSTOP_EXTREMES = Template(
    id="T_race_pitstop_extremes", intent="pit_stops",
    required=("race_id",), optional=("slowest",), defaults={"slowest": False},
    scope="Pit-stop data starts in 2011. Duration is pit-lane time, not only stationary time."
          " Stops are ordered by milliseconds.",
    cypher="""
MATCH (race:Race {raceId: $race_id})<-[:FOR_RACE]-(p:PitStop)-[:BY_DRIVER]->(d:Driver)
WHERE p.milliseconds IS NOT NULL
RETURN race.name AS Race, race.year AS Year, d.forename + ' ' + d.surname AS Driver,
       p.stop AS Stop_Number, p.lap AS Lap, p.duration AS Duration,
       p.milliseconds AS Milliseconds
ORDER BY CASE WHEN $slowest THEN -p.milliseconds ELSE p.milliseconds END, Driver
LIMIT 5
""",
    graph_cypher="""
MATCH (race:Race {raceId: $race_id})<-[f:FOR_RACE]-(p:PitStop)-[b:BY_DRIVER]->(d:Driver)
WHERE p.milliseconds IS NOT NULL
WITH race, f, p, b, d
ORDER BY CASE WHEN $slowest THEN -p.milliseconds ELSE p.milliseconds END, d.surname
LIMIT 5
RETURN [race, p, d] AS nodes, [f, b] AS rels
LIMIT 5
""")

SEASON_DRIVER_POINTS = Template(
    id="T_season_driver_points", intent="season_overview",
    required=("year",), optional=("limit",), defaults={"limit": 5},
    scope=GP_POINTS + " These are summed race points, not official championship standings"
          " (before 1991 only a driver's best results counted).",
    cypher="""
MATCH (:Season {year: $year})<-[:IN_SEASON]-(:Race)<-[:FOR_RACE]-(res:Result)-[:BY_DRIVER]->(d:Driver)
WITH d, sum(res.points) AS points, count(CASE WHEN res.position = 1 THEN 1 END) AS wins
RETURN $year AS Season, d.forename + ' ' + d.surname AS Driver, points AS Grand_Prix_Points, wins AS Wins
ORDER BY Grand_Prix_Points DESC, Wins DESC, Driver
LIMIT $limit
""")

DRIVER_PROFILE = Template(
    id="T_driver_profile", intent="driver_info",
    required=("driver_id",),
    scope="Code and permanent number are not recorded for many older drivers.",
    cypher="""
MATCH (d:Driver {driverId: $driver_id})
RETURN d.forename + ' ' + d.surname AS Driver, d.forename AS Forename, d.surname AS Surname,
       d.nationality AS Nationality, toString(d.dob) AS Date_Of_Birth,
       d.code AS Code, d.number AS Permanent_Number
LIMIT 1
""")

CONSTRUCTOR_PROFILE = Template(
    id="T_constructor_profile", intent="constructor_info",
    required=("constructor_id",),
    scope="Renamed teams are separate constructors in this data.",
    cypher="""
MATCH (team:Constructor {constructorId: $constructor_id})
OPTIONAL MATCH (team)<-[:FOR_CONSTRUCTOR]-(:Result)-[:FOR_RACE]->(race:Race)
RETURN team.constructor_name AS Constructor, team.constructor_nationality AS Nationality,
       min(race.year) AS First_Season, max(race.year) AS Last_Season,
       count(DISTINCT race) AS Races_Entered
LIMIT 1
""")

RANK_DRIVERS = Template(
    id="T_rank_drivers", intent="records_rankings",
    required=("metric",),
    optional=("year_from", "year_to", "circuit_id", "nationality", "limit"),
    defaults={"limit": 5, "not_started": NOT_A_START},
    scope="Poles mean starting from grid position 1. " + GP_POINTS +
          " Fastest-lap data starts in 2004.",
    cypher="""
MATCH (d:Driver)<-[:BY_DRIVER]-(res:Result)-[:FOR_RACE]->(race:Race)-[:AT_CIRCUIT]->(c:Circuit),
      (res)-[:HAS_STATUS]->(st:Status)
WHERE ($year_from IS NULL OR race.year >= $year_from)
  AND ($year_to IS NULL OR race.year <= $year_to)
  AND ($circuit_id IS NULL OR c.circuitId = $circuit_id)
  AND ($nationality IS NULL OR d.nationality = $nationality)
WITH d,
     count(DISTINCT CASE WHEN res.position = 1 THEN race END) AS wins,
     count(DISTINCT CASE WHEN res.position <= 3 THEN race END) AS podiums,
     count(DISTINCT CASE WHEN res.grid = 1 THEN race END) AS poles,
     sum(res.points) AS points,
     count(DISTINCT CASE WHEN NOT st.status IN $not_started THEN race END) AS starts,
     count(DISTINCT CASE WHEN res.rank = 1 THEN race END) AS fastestLaps
WITH d, CASE $metric
          WHEN 'wins' THEN wins WHEN 'podiums' THEN podiums WHEN 'poles' THEN poles
          WHEN 'points' THEN points WHEN 'starts' THEN starts
          WHEN 'fastest_laps' THEN fastestLaps END AS value
WHERE value > 0
RETURN d.forename + ' ' + d.surname AS Driver, $metric AS Metric, value AS Value
ORDER BY Value DESC, Driver
LIMIT $limit
""")

SEASONS_COVERED = Template(
    id="T_seasons_covered", intent="dataset_stats",
    optional=("year_from", "year_to"),
    scope="Describes what this knowledge graph records.",
    cypher="""
MATCH (s:Season)
WHERE ($year_from IS NULL OR s.year >= $year_from)
  AND ($year_to IS NULL OR s.year <= $year_to)
WITH count(s) AS seasons, min(s.year) AS earliest, max(s.year) AS latest
WHERE seasons > 0
RETURN seasons AS Seasons_Recorded, earliest AS Earliest_Season, latest AS Latest_Season
LIMIT 1
""")

TEMPLATES = {t.id: t for t in (
    DRIVER_STATS, CONSTRUCTOR_STATS, H2H_TEAMMATES, RACE_CLASSIFICATION, CIRCUIT_PROFILE,
    RACE_GRID_GAINS, PITSTOP_EXTREMES, SEASON_DRIVER_POINTS, DRIVER_PROFILE,
    CONSTRUCTOR_PROFILE, RANK_DRIVERS, SEASONS_COVERED,
)}
