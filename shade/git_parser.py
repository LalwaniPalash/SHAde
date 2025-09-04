#!/usr/bin/env python3
"""Git integration module for extracting commit data."""

import subprocess
import re
from datetime import datetime
from typing import List, Dict, Optional, NamedTuple
from pathlib import Path


class Commit(NamedTuple):
    """Represents a Git commit with essential metadata."""
    sha: str
    author: str
    date: datetime
    subject: str
    additions: int = 0
    deletions: int = 0


class GitParser:
    """Handles Git repository parsing and commit extraction."""
    
    def __init__(self, repo_path: str):
        """Initialize with repository path.
        
        Args:
            repo_path: Path to the Git repository
        """
        self.repo_path = Path(repo_path).resolve()
        if not self._is_git_repo():
            raise ValueError(f"Not a Git repository: {repo_path}")
    
    def _is_git_repo(self) -> bool:
        """Check if the path is a valid Git repository."""
        try:
            result = subprocess.run(
                ["git", "-C", str(self.repo_path), "rev-parse", "--git-dir"],
                capture_output=True,
                text=True,
                check=True
            )
            return result.returncode == 0
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False
    
    def get_commits(self, limit: Optional[int] = None) -> List[Commit]:
        """Extract all commits from the repository.
        
        Args:
            limit: Maximum number of commits to retrieve
            
        Returns:
            List of Commit objects sorted by date (oldest first)
        """
        # Format: SHA%x1fAuthor%x1fDate%x1fSubject
        cmd = [
            "git", "-C", str(self.repo_path),
            "log", "--pretty=%H%x1f%an%x1f%ad%x1f%s",
            "--date=iso", "--all"
        ]
        
        if limit:
            cmd.extend(["-n", str(limit)])
        
        try:
            result = subprocess.run(
                cmd, capture_output=True, text=True, check=True
            )
        except subprocess.CalledProcessError as e:
            raise RuntimeError(f"Failed to get commits: {e.stderr}")
        
        commits = []
        for line in result.stdout.strip().split('\n'):
            if not line:
                continue
                
            parts = line.split('\x1f')
            if len(parts) >= 4:
                sha, author, date_str, subject = parts[:4]
                
                # Parse ISO date
                try:
                    date = datetime.fromisoformat(date_str.replace(' ', 'T'))
                except ValueError:
                    # Fallback for different date formats
                    date = datetime.now()
                
                commits.append(Commit(
                    sha=sha,
                    author=author,
                    date=date,
                    subject=subject
                ))
        
        # Sort by date (oldest first) for stable ordering
        commits.sort(key=lambda c: c.date)
        return commits
    
    def get_commit_stats(self, sha: str) -> Dict[str, int]:
        """Get diff statistics for a specific commit.
        
        Args:
            sha: Commit SHA hash
            
        Returns:
            Dictionary with 'additions' and 'deletions' counts
        """
        try:
            result = subprocess.run([
                "git", "-C", str(self.repo_path),
                "show", "--shortstat", "--format=", sha
            ], capture_output=True, text=True, check=True)
            
            stats = {"additions": 0, "deletions": 0}
            
            # Parse shortstat output: "1 file changed, 5 insertions(+), 2 deletions(-)"
            shortstat = result.stdout.strip()
            if shortstat:
                # Extract insertions
                insertions_match = re.search(r'(\d+) insertion', shortstat)
                if insertions_match:
                    stats["additions"] = int(insertions_match.group(1))
                
                # Extract deletions
                deletions_match = re.search(r'(\d+) deletion', shortstat)
                if deletions_match:
                    stats["deletions"] = int(deletions_match.group(1))
            
            return stats
            
        except subprocess.CalledProcessError:
            return {"additions": 0, "deletions": 0}
    
    def detect_hash_type(self) -> str:
        """Detect the hash algorithm used by the repository.
        
        Returns:
            'sha1' or 'sha256'
        """
        try:
            result = subprocess.run([
                "git", "-C", str(self.repo_path),
                "rev-parse", "HEAD"
            ], capture_output=True, text=True, check=True)
            
            sha = result.stdout.strip()
            return "sha256" if len(sha) == 64 else "sha1"
            
        except subprocess.CalledProcessError:
            return "sha1"  # Default fallback
    
    def get_commit_with_stats(self, sha: str) -> Optional[Commit]:
        """Get a single commit with diff statistics.
        
        Args:
            sha: Commit SHA hash
            
        Returns:
            Commit object with stats, or None if not found
        """
        commits = self.get_commits(limit=1000)  # Search recent commits
        
        for commit in commits:
            if commit.sha.startswith(sha):
                stats = self.get_commit_stats(commit.sha)
                return commit._replace(
                    additions=stats["additions"],
                    deletions=stats["deletions"]
                )
        
        return None
    
    def get_recent_commits(self, limit: int = 10) -> List[Commit]:
        """Get recent commits from the repository.
        
        Args:
            limit: Maximum number of commits to retrieve
            
        Returns:
            List of Commit objects, most recent first
        """
        try:
            # Get commit log with specified format
            result = subprocess.run([
                'git', 'log', f'--max-count={limit}',
                '--pretty=format:%H|%an|%ad|%s',
                '--date=iso'
            ], cwd=self.repo_path, capture_output=True, text=True, check=True)
            
            commits = []
            for line in result.stdout.strip().split('\n'):
                if line:
                    parts = line.split('|', 3)
                    if len(parts) == 4:
                        sha, author, date_str, subject = parts
                        date = datetime.fromisoformat(date_str.replace(' ', 'T'))
                        
                        # Get diff stats for this commit
                        stats = self.get_commit_stats(sha)
                        
                        commits.append(Commit(
                            sha=sha,
                            author=author,
                            date=date,
                            subject=subject,
                            additions=stats["additions"],
                            deletions=stats["deletions"]
                        ))
            
            return commits
            
        except subprocess.CalledProcessError as e:
            raise RuntimeError(f"Failed to get commits: {e}")
    
    def get_latest_commit(self) -> Optional[Commit]:
        """Get the latest commit (HEAD).
        
        Returns:
            Latest Commit object or None if no commits found
        """
        commits = self.get_recent_commits(1)
        return commits[0] if commits else None
    
    def get_commit(self, commit_hash: str) -> Optional[Commit]:
        """Get a specific commit by hash.
        
        Args:
            commit_hash: Full or partial commit hash
            
        Returns:
            Commit object or None if not found
        """
        try:
            # Get commit info
            result = subprocess.run([
                'git', 'show', '--no-patch',
                '--pretty=format:%H|%an|%ad|%s',
                '--date=iso', commit_hash
            ], cwd=self.repo_path, capture_output=True, text=True, check=True)
            
            line = result.stdout.strip()
            if line:
                parts = line.split('|', 3)
                if len(parts) == 4:
                    sha, author, date_str, subject = parts
                    date = datetime.fromisoformat(date_str.replace(' ', 'T'))
                    
                    # Get diff stats for this commit
                    stats = self.get_commit_stats(sha)
                    
                    return Commit(
                        sha=sha,
                        author=author,
                        date=date,
                        subject=subject,
                        additions=stats["additions"],
                        deletions=stats["deletions"]
                    )
            
            return None
            
        except subprocess.CalledProcessError:
            return None
    
    def get_commit(self, sha: str) -> Optional[Commit]:
        """Get a specific commit by SHA.
        
        Args:
            sha: Commit SHA hash (can be partial)
            
        Returns:
            Commit object or None if not found
        """
        try:
            # Get commit info
            result = subprocess.run([
                "git", "-C", str(self.repo_path),
                "show", "--format=%H|%an|%ai|%s", "--no-patch", sha
            ], capture_output=True, text=True, check=True)
            
            line = result.stdout.strip()
            if line:
                parts = line.split('|', 3)
                if len(parts) >= 4:
                    full_sha, author, date_str, subject = parts[:4]
                    
                    # Parse ISO date
                    try:
                        date = datetime.fromisoformat(date_str.replace(' ', 'T'))
                    except ValueError:
                        date = datetime.now()
                    
                    # Get diff stats
                    stats = self.get_commit_stats(full_sha)
                    
                    return Commit(
                        sha=full_sha,
                        author=author,
                        date=date,
                        subject=subject,
                        additions=stats["additions"],
                        deletions=stats["deletions"]
                    )
            
            return None
            
        except subprocess.CalledProcessError:
            return None