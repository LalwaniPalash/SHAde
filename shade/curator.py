"""Curator module for selecting visually striking commits for poster layouts."""

import math
from typing import List, Tuple, Dict, Any
from dataclasses import dataclass
from .git_parser import Commit
from .color_engine import ColorEngine, ColorTheme
from .deterministic_random import DeterministicRandom


@dataclass
class CommitScore:
    """Score for a commit's visual appeal."""
    commit: Commit
    color_diversity: float
    activity_score: float
    temporal_spread: float
    total_score: float


class CommitCurator:
    """Curates commits for visually striking poster layouts."""
    
    def __init__(self, color_theme: ColorTheme = None):
        self.color_engine = ColorEngine(color_theme or ColorTheme('vibrant'))
    
    def select_striking_commits(self, commits: List[Commit], count: int = 12) -> List[Commit]:
        """Select the most visually striking commits from a list.
        
        Args:
            commits: List of commits to choose from
            count: Number of commits to select (default: 12)
            
        Returns:
            List of selected commits ordered by visual appeal
        """
        if len(commits) <= count:
            return commits
        
        # Score all commits
        scored_commits = []
        for commit in commits:
            score = self._score_commit(commit, commits)
            scored_commits.append(score)
        
        # Sort by total score (descending)
        scored_commits.sort(key=lambda x: x.total_score, reverse=True)
        
        # Apply diversity filter to avoid too similar commits
        selected = self._apply_diversity_filter(scored_commits, count)
        
        return [score.commit for score in selected]
    
    def _score_commit(self, commit: Commit, all_commits: List[Commit]) -> CommitScore:
        """Score a commit based on visual appeal factors."""
        # Generate colors for this commit
        colors = self.color_engine.generate_palette(commit.sha)
        
        # Color diversity score (0-1)
        color_diversity = self._calculate_color_diversity(colors)
        
        # Activity score based on additions/deletions (0-1)
        activity_score = self._calculate_activity_score(commit, all_commits)
        
        # Temporal spread score (0-1)
        temporal_spread = self._calculate_temporal_spread(commit, all_commits)
        
        # Weighted total score
        total_score = (
            color_diversity * 0.4 +
            activity_score * 0.4 +
            temporal_spread * 0.2
        )
        
        return CommitScore(
            commit=commit,
            color_diversity=color_diversity,
            activity_score=activity_score,
            temporal_spread=temporal_spread,
            total_score=total_score
        )
    
    def _calculate_color_diversity(self, colors) -> float:
        """Calculate color diversity score based on palette variation."""
        if len(colors) < 2:
            return 0.0
        
        # Calculate average distance between colors in OKLCH space
        total_distance = 0.0
        comparisons = 0
        
        for i, color1 in enumerate(colors):
            for j, color2 in enumerate(colors[i+1:], i+1):
                # Convert to OKLCH for better perceptual distance
                oklch1 = color1.to_oklch()
                oklch2 = color2.to_oklch()
                
                # Simple distance in OKLCH space
                dl = abs(oklch1.l - oklch2.l)
                dc = abs(oklch1.c - oklch2.c)
                dh = min(abs(oklch1.h - oklch2.h), 360 - abs(oklch1.h - oklch2.h))
                
                distance = math.sqrt(dl**2 + dc**2 + (dh/360)**2)
                total_distance += distance
                comparisons += 1
        
        if comparisons == 0:
            return 0.0
        
        avg_distance = total_distance / comparisons
        # Normalize to 0-1 range (assuming max distance is around 2.0)
        return min(avg_distance / 2.0, 1.0)
    
    def _calculate_activity_score(self, commit: Commit, all_commits: List[Commit]) -> float:
        """Calculate activity score based on code changes."""
        total_changes = commit.additions + commit.deletions
        
        if total_changes == 0:
            return 0.0
        
        # Find max changes in the dataset for normalization
        max_changes = max((c.additions + c.deletions for c in all_commits), default=1)
        
        # Use logarithmic scale to avoid extreme outliers dominating
        normalized_changes = math.log(total_changes + 1) / math.log(max_changes + 1)
        
        # Apply sigmoid to create a nice curve (more interesting than linear)
        return 1 / (1 + math.exp(-6 * (normalized_changes - 0.5)))
    
    def _calculate_temporal_spread(self, commit: Commit, all_commits: List[Commit]) -> float:
        """Calculate temporal spread score (prefer commits from different time periods)."""
        if len(all_commits) < 2:
            return 1.0
        
        # Get all commit dates
        dates = [c.date for c in all_commits]
        min_date = min(dates)
        max_date = max(dates)
        
        if min_date == max_date:
            return 1.0
        
        # Calculate position in timeline (0-1)
        timeline_position = (commit.date - min_date) / (max_date - min_date)
        
        # Prefer commits that are not too clustered in time
        # Use a function that gives higher scores to commits in less dense areas
        density = self._calculate_temporal_density(commit, all_commits)
        
        # Combine timeline position variety with low density preference
        spread_score = (1 - density) * 0.7 + abs(timeline_position - 0.5) * 0.3
        
        return spread_score
    
    def _calculate_temporal_density(self, commit: Commit, all_commits: List[Commit]) -> float:
        """Calculate how densely packed commits are around this commit's time."""
        # Count commits within a time window around this commit
        time_window = 86400 * 7  # 7 days in seconds
        
        nearby_commits = 0
        for other_commit in all_commits:
            if abs((commit.date - other_commit.date).total_seconds()) <= time_window:
                nearby_commits += 1
        
        # Normalize by total commits
        density = nearby_commits / len(all_commits)
        return min(density, 1.0)
    
    def _apply_diversity_filter(self, scored_commits: List[CommitScore], count: int) -> List[CommitScore]:
        """Apply diversity filter to avoid selecting too similar commits."""
        if len(scored_commits) <= count:
            return scored_commits
        
        selected = []
        remaining = scored_commits.copy()
        
        # Always take the highest scoring commit first
        selected.append(remaining.pop(0))
        
        # For remaining slots, balance score with diversity
        while len(selected) < count and remaining:
            best_candidate = None
            best_diversity_score = -1
            best_index = -1
            
            for i, candidate in enumerate(remaining):
                # Calculate diversity score relative to already selected commits
                diversity_score = self._calculate_diversity_score(candidate, selected)
                
                # Combine original score with diversity bonus
                combined_score = candidate.total_score * 0.6 + diversity_score * 0.4
                
                if combined_score > best_diversity_score:
                    best_diversity_score = combined_score
                    best_candidate = candidate
                    best_index = i
            
            if best_candidate:
                selected.append(remaining.pop(best_index))
            else:
                break
        
        return selected
    
    def _calculate_diversity_score(self, candidate: CommitScore, selected: List[CommitScore]) -> float:
        """Calculate how diverse a candidate is compared to already selected commits."""
        if not selected:
            return 1.0
        
        total_diversity = 0.0
        
        for selected_commit in selected:
            # Time diversity
            time_diff = abs((candidate.commit.date - selected_commit.commit.date).total_seconds())
            time_diversity = min(time_diff / (86400 * 30), 1.0)  # Normalize to 30 days
            
            # SHA diversity (hash-based)
            sha_diversity = self._calculate_sha_diversity(candidate.commit.sha, selected_commit.commit.sha)
            
            # Activity diversity
            candidate_activity = candidate.commit.additions + candidate.commit.deletions
            selected_activity = selected_commit.commit.additions + selected_commit.commit.deletions
            activity_diversity = abs(candidate_activity - selected_activity) / max(candidate_activity + selected_activity, 1)
            
            # Combined diversity for this pair
            pair_diversity = (time_diversity * 0.4 + sha_diversity * 0.4 + activity_diversity * 0.2)
            total_diversity += pair_diversity
        
        # Average diversity across all selected commits
        return total_diversity / len(selected)
    
    def _calculate_sha_diversity(self, sha1: str, sha2: str) -> float:
        """Calculate diversity based on SHA hash differences."""
        # Compare first 8 characters of SHA
        sha1_prefix = sha1[:8]
        sha2_prefix = sha2[:8]
        
        differences = sum(c1 != c2 for c1, c2 in zip(sha1_prefix, sha2_prefix))
        return differences / 8.0