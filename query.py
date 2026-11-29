import os
from pathlib import Path

import requests
import yaml
from dotenv import load_dotenv
from typing import Dict, Optional

BASE_DIR = Path(__file__).resolve().parent
GEO_DIR = BASE_DIR / "Geo"

load_dotenv(BASE_DIR / ".env")

class GitHubGraphQL:
    def __init__(self, token: Optional[str] = None):
        self.endpoint = "https://api.github.com/graphql"
        self.headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}" if token else ""
        }

    def get_repository_files(self, owner: str, repo: str, branch: str, path: str) -> Dict:
        """
        使用 GraphQL 查询仓库指定路径下的文件
        
        Args:
            owner: 仓库所有者
            repo: 仓库名称
            branch: 分支名称
            path: 目录路径
        """
        query = """
        query ($owner: String!, $repo: String!, $expression: String!) {
          repository(owner: $owner, name: $repo) {
            object(expression: $expression) {
              ... on Tree {
                entries {
                  name
                  path
                  type
                }
              }
            }
          }
        }
        """
        
        variables = {
            "owner": owner,
            "repo": repo,
            "expression": f"{branch}:{path}"
        }
        
        try:
            response = requests.post(
                self.endpoint,
                json={"query": query, "variables": variables},
                headers=self.headers
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            print(f"Request failed: {e}")
            return {}

def process_v2fly_data(client: GitHubGraphQL) -> Dict:
    """处理 v2fly 仓库数据"""
    result = client.get_repository_files(
        owner="v2fly",
        repo="domain-list-community",
        branch="master",
        path="data"
    )
    
    if not result or "data" not in result:
        return {}
    
    entries = result["data"]["repository"]["object"]["entries"]
    return {
        entry["name"]: f"https://raw.githubusercontent.com/v2fly/domain-list-community/master/data/{entry['name']}"
        for entry in entries
    }

def process_meta_data(client: GitHubGraphQL) -> Dict:
    """处理 MetaCubeX 仓库数据"""
    result = client.get_repository_files(
        owner="MetaCubeX",
        repo="meta-rules-dat",
        branch="meta",
        path="geo/geosite"
    )
    
    if not result or "data" not in result:
        return {}
    
    entries = result["data"]["repository"]["object"]["entries"]
    return {
        entry["name"].replace(".yaml", ""): f"https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geosite/{entry['name']}"
        for entry in entries
        if entry["name"].endswith(".yaml")
    }

def save_to_yaml(data: Dict, filename: Path):
    filename = Path(filename)
    filename.parent.mkdir(parents=True, exist_ok=True)
    try:
        with open(filename, "w", encoding="utf-8", newline="\n") as file:
            yaml.dump(data, file, allow_unicode=True)
        print(f"Data has been saved to {filename.as_posix()}.")
    except OSError as e:
        print(f"Error saving file {filename.as_posix()}: {e}")

def main():
    # 初始化 GraphQL 客户端
    # token 从 .env 的 GITHUB_TOKEN 读取，不要硬编码
    client = GitHubGraphQL(os.environ.get("GITHUB_TOKEN"))
    
    # 处理 v2fly 数据
    v2fly_data = process_v2fly_data(client)
    if v2fly_data:
        save_to_yaml(v2fly_data, GEO_DIR / "v2fly_geosite_data.yaml")
    
    # 处理 meta 数据
    meta_data = process_meta_data(client)
    if meta_data:
        save_to_yaml(meta_data, GEO_DIR / "meta_geosite_data.yaml")

if __name__ == "__main__":
    main()
