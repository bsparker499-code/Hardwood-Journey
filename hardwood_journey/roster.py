"""Draft participation, executable trades, and roster depth-chart management."""

from __future__ import annotations

from dataclasses import dataclass, field

from .draft import DraftPick
from .pro_leagues import ProPlayer
from .trades import TradeEvaluation, TradeProposal, evaluate_trade


@dataclass(slots=True)
class TeamRoster:
    team: str
    players: dict[str, ProPlayer] = field(default_factory=dict)
    maximum_size: int = 15
    depth_chart: dict[str, list[str]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.team.strip() or self.maximum_size < 1:
            raise ValueError("Roster needs a team name and a positive maximum size")
        if len(self.players) > self.maximum_size:
            raise ValueError("Roster exceeds its maximum size")
        if any(player_id != player.player_id for player_id, player in self.players.items()):
            raise ValueError("Roster keys must match player IDs")
        self._validate_depth_chart(self.depth_chart)

    @staticmethod
    def _normalize_position(position: str) -> str:
        value = position.strip().upper()
        if value not in {"PG", "SG", "SF", "PF", "C"}:
            raise ValueError(f"Unknown basketball position: {position}")
        return value

    def _validate_depth_chart(self, chart: dict[str, list[str]]) -> None:
        assigned: set[str] = set()
        for position, player_ids in chart.items():
            self._normalize_position(position)
            if len(set(player_ids)) != len(player_ids):
                raise ValueError("A player cannot appear twice in one depth-chart position")
            for player_id in player_ids:
                if player_id not in self.players:
                    raise ValueError(f"Depth chart references unknown player: {player_id}")
                if player_id in assigned:
                    raise ValueError("A player may occupy only one depth-chart position")
                assigned.add(player_id)

    def add_player(self, player: ProPlayer) -> None:
        if player.player_id in self.players:
            raise ValueError(f"Player {player.player_id} is already on {self.team}")
        if len(self.players) >= self.maximum_size:
            raise ValueError(f"{self.team} roster is full")
        player.team = self.team
        self.players[player.player_id] = player

    def remove_player(self, player_id: str) -> ProPlayer:
        try:
            player = self.players.pop(player_id)
        except KeyError as exc:
            raise ValueError(f"Player {player_id} is not on {self.team}") from exc
        for position in tuple(self.depth_chart):
            self.depth_chart[position] = [item for item in self.depth_chart[position] if item != player_id]
            if not self.depth_chart[position]:
                del self.depth_chart[position]
        player.team = None
        return player

    def set_depth_chart(self, position: str, player_ids: list[str] | tuple[str, ...]) -> None:
        normalized = self._normalize_position(position)
        ids = list(player_ids)
        if len(set(ids)) != len(ids):
            raise ValueError("A player cannot appear twice in one depth-chart position")
        for player_id in ids:
            if player_id not in self.players:
                raise ValueError(f"Player {player_id} is not on {self.team}")
            for other_position, chart_ids in self.depth_chart.items():
                if other_position != normalized and player_id in chart_ids:
                    raise ValueError(f"Player {player_id} is already assigned at {other_position}")
        self.depth_chart[normalized] = ids

    def get_depth_chart(self, position: str) -> tuple[ProPlayer, ...]:
        normalized = self._normalize_position(position)
        return tuple(self.players[player_id] for player_id in self.depth_chart.get(normalized, ()))

    def best_lineup(self, positions: tuple[str, ...] = ("PG", "SG", "SF", "PF", "C")) -> dict[str, ProPlayer | None]:
        """Return the first player on each depth chart, or None when unfilled."""
        return {
            self._normalize_position(position): next(iter(self.get_depth_chart(position)), None)
            for position in positions
        }


@dataclass(frozen=True, slots=True)
class DraftSigning:
    pick: DraftPick
    player: ProPlayer


@dataclass(frozen=True, slots=True)
class TradeExecution:
    evaluation: TradeEvaluation
    completed: bool
    transferred_to_a: tuple[str, ...] = ()
    transferred_to_b: tuple[str, ...] = ()


@dataclass(slots=True)
class RosterManager:
    rosters: dict[str, TeamRoster] = field(default_factory=dict)
    draft_signings: list[DraftSigning] = field(default_factory=list)
    completed_trades: list[TradeExecution] = field(default_factory=list)

    def create_team(self, team: str, *, maximum_size: int = 15) -> TeamRoster:
        if team in self.rosters:
            raise ValueError(f"Roster already exists for {team}")
        roster = TeamRoster(team, maximum_size=maximum_size)
        self.rosters[team] = roster
        return roster

    def roster(self, team: str) -> TeamRoster:
        try:
            return self.rosters[team]
        except KeyError as exc:
            raise ValueError(f"Unknown team roster: {team}") from exc

    def apply_draft_pick(self, pick: DraftPick, prospect: ProPlayer) -> DraftSigning:
        """Sign the prospect named by an actual generated draft pick."""
        if pick.player_id != prospect.player_id:
            raise ValueError("Draft pick player ID does not match prospect")
        if prospect.team is not None and prospect.team != pick.team:
            raise ValueError("Prospect is already assigned to another team")
        roster = self.roster(pick.team)
        if prospect.player_id in roster.players:
            raise ValueError("Prospect is already on the drafting team's roster")
        if len(roster.players) >= roster.maximum_size:
            raise ValueError(f"{pick.team} roster is full")
        roster.add_player(prospect)
        signing = DraftSigning(pick, prospect)
        self.draft_signings.append(signing)
        return signing

    def execute_trade(self, proposal: TradeProposal, *, matching_tolerance: float = 1.10) -> TradeExecution:
        """Evaluate and atomically transfer the exact assets listed in a trade proposal."""
        roster_a = self.roster(proposal.team_a)
        roster_b = self.roster(proposal.team_b)
        ids_a = [asset.player_id for asset in proposal.team_a_sends]
        ids_b = [asset.player_id for asset in proposal.team_b_sends]
        reasons: list[str] = []
        if len(set(ids_a)) != len(ids_a) or len(set(ids_b)) != len(ids_b):
            reasons.append("A player cannot be included more than once in a trade")

        for asset in proposal.team_a_sends:
            player = roster_a.players.get(asset.player_id)
            if player is None:
                reasons.append(f"{asset.player_id} is not on {proposal.team_a}")
            elif (asset.salary, asset.overall) != (player.salary, player.overall):
                reasons.append(f"Trade asset details do not match roster player {asset.player_id}")
        for asset in proposal.team_b_sends:
            player = roster_b.players.get(asset.player_id)
            if player is None:
                reasons.append(f"{asset.player_id} is not on {proposal.team_b}")
            elif (asset.salary, asset.overall) != (player.salary, player.overall):
                reasons.append(f"Trade asset details do not match roster player {asset.player_id}")

        evaluation = evaluate_trade(proposal, matching_tolerance=matching_tolerance)
        if reasons:
            evaluation = TradeEvaluation(
                False,
                tuple((*evaluation.reasons, *reasons)),
                evaluation.team_a_salary_change,
                evaluation.team_b_salary_change,
                evaluation.team_a_value_change,
                evaluation.team_b_value_change,
            )
        if not evaluation.accepted:
            return TradeExecution(evaluation, False)

        # Validate post-trade capacity before mutating either roster.
        new_size_a = len(roster_a.players) - len(ids_a) + len(ids_b)
        new_size_b = len(roster_b.players) - len(ids_b) + len(ids_a)
        if new_size_a > roster_a.maximum_size or new_size_b > roster_b.maximum_size:
            capacity_error = TradeEvaluation(
                False,
                (*evaluation.reasons, "Trade would exceed a team's roster limit"),
                evaluation.team_a_salary_change,
                evaluation.team_b_salary_change,
                evaluation.team_a_value_change,
                evaluation.team_b_value_change,
            )
            return TradeExecution(capacity_error, False)

        moving_a = [roster_a.players[player_id] for player_id in ids_a]
        moving_b = [roster_b.players[player_id] for player_id in ids_b]
        for player_id in ids_a:
            roster_a.remove_player(player_id)
        for player_id in ids_b:
            roster_b.remove_player(player_id)
        for player in moving_b:
            roster_a.add_player(player)
        for player in moving_a:
            roster_b.add_player(player)

        execution = TradeExecution(evaluation, True, tuple(ids_b), tuple(ids_a))
        self.completed_trades.append(execution)
        return execution
