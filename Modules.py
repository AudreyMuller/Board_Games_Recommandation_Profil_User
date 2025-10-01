# -*- coding: utf-8 -*-
"""
Created on Fri Sep 19 21:57:10 2025

@author: souri
"""

import requests
from xml.etree import ElementTree
import time
from bs4 import BeautifulSoup
import pandas as pd
import re
import os
from dotenv import load_dotenv

#%% PARAMETERS

# LOAD .ENV parameters 
load_dotenv()
bgg_user = os.getenv("BGG_USER")
TOP_abstract_rank =  int(os.getenv("TOP_abstract_rank"))
TOP_CGS_rank =  int(os.getenv("TOP_CGS_rank"))
TOP_children_rank = int(os.getenv("TOP_children_rank"))
TOP_family_rank = int(os.getenv("TOP_family_rank"))
TOP_party_rank = int(os.getenv("TOP_party_rank"))
TOP_strategy_rank = int(os.getenv("TOP_strategy_rank"))
TOP_thematic_rank = int(os.getenv("TOP_thematic_rank"))
TOP_wargame_rank = int(os.getenv("TOP_wargame_rank"))


def get_bgg_csv_filtered():
    #%% READ BGG CSV
    df_rank = pd.read_csv(r"data\boardgames_ranks.csv",sep=',')

    # delete expansion rows
    df_rank = df_rank[df_rank['is_expansion']!=1]

    # %% Get the list of wanted games
    TOP_abstract = df_rank['abstracts_rank']<=TOP_abstract_rank
    TOP_CGS = df_rank['cgs_rank']<=TOP_CGS_rank
    TOP_children = df_rank['childrensgames_rank']<=TOP_children_rank
    TOP_family = df_rank['familygames_rank']<=TOP_family_rank
    TOP_party = df_rank['partygames_rank']<=TOP_party_rank
    TOP_strategy = df_rank['strategygames_rank']<=TOP_strategy_rank
    TOP_thematic = df_rank['thematic_rank']<=TOP_thematic_rank
    TOP_wargame = df_rank['wargames_rank']<=TOP_wargame_rank

    df_wanted_games = df_rank[TOP_abstract | TOP_CGS | TOP_children | TOP_family | TOP_party | TOP_strategy | TOP_thematic | TOP_wargame]

    return df_wanted_games


def get_user_collection(username=bgg_user, own=1, retries=10, delay=5):
    url = f"https://boardgamegeek.com/xmlapi2/collection?username={username}&own={own}&stats=1"
    
    for attempt in range(retries):
        print(f"Tentative {attempt+1}...")
        r = requests.get(url)
        
        if r.status_code == 200 and b"<message>" not in r.content:
            return r.content  # XML de la collection
            
        # Sinon on attend avant de retenter
        time.sleep(delay)
    
    raise TimeoutError("Impossible de récupérer la collection après plusieurs tentatives.")
         
          

def parse_user_collection(xml_content):
    '''
    Parse xml_content
    Récèpère la liste des ID des jeux de la collection du user
    '''
    tree = ElementTree.fromstring(xml_content)
    data = []

    for item in tree.findall("item"):
        # identifiant et titre (optionnel mais utile)
        objectid = item.attrib.get("objectid")
        data.append(objectid)
    return data



def safe_get_attr(elem, attr="value", default=None):
    """Retourne l'attribut si l'élément existe, sinon default"""
    if elem is not None and attr in elem.attrib:
        return elem.attrib[attr]
    return default

def safe_get_text(elem, default=None):
    """Retourne le texte si l'élément existe, sinon default"""
    if elem is not None and elem.text:
        return elem.text.strip()
    return default

def call_BGG_API(list_ID):
    # Initialize new elements
    dict_games = {}
    dict_games['id'] = list_ID
    dict_games["description"] = []
    dict_games["minplayers"] = []
    dict_games["maxplayers"] = []
    dict_games["minage"] = []
    dict_games["playingtime"] = []
    dict_games["suggested_players"] = []
    dict_games["suggested_age"] = []
    dict_games["language_dependence"] = []
    dict_games["categories"] = []
    dict_games["mechanics"] = []
    dict_games["families"] = []

    for ID_game in dict_games["id"]:   # ⚠️ corrige -> dict_games[id] plantait
        API_links = f"https://boardgamegeek.com/xmlapi2/thing?id={ID_game}&type=boardgame"

        try:
            time.sleep(5)
            response_game = requests.get(API_links)

            if response_game.status_code == 200:
                tree_game = ElementTree.fromstring(response_game.content)
                item = tree_game.find("item")
                if item is None:
                    continue

                # Global information
                description = safe_get_text(item.find("description"))
                minplayers = safe_get_attr(item.find("minplayers"))
                maxplayers = safe_get_attr(item.find("maxplayers"))
                minage = safe_get_attr(item.find("minage"))
                playingtime = safe_get_attr(item.find("playingtime"))

                # Polls
                suggested_players = None
                suggested_age = None
                language_dep = None

                for poll in item.findall("poll"):
                    if poll.attrib.get("name") == "suggested_numplayers":
                        suggested_players = []
                        for results in poll.findall("results"):
                            numplayers = results.attrib.get("numplayers")
                            votes = {r.attrib["value"]: r.attrib["numvotes"] for r in results.findall("result")}
                            suggested_players.append({numplayers: votes})
                    elif poll.attrib.get("name") == "suggested_playerage":
                        suggested_age = [{r.attrib["value"]: r.attrib["numvotes"]} for r in poll.findall("results/result")]
                    elif poll.attrib.get("name") == "language_dependence":
                        language_dep = [{r.attrib["value"]: r.attrib["numvotes"]} for r in poll.findall("results/result")]

                # Links
                categories = [l.attrib["value"] for l in item.findall("link[@type='boardgamecategory']")]
                mechanics = [l.attrib["value"] for l in item.findall("link[@type='boardgamemechanic']")]
                families = [l.attrib["value"] for l in item.findall("link[@type='boardgamefamily']")]

                # Append to dict
                dict_games["description"].append(description)
                dict_games["minplayers"].append(minplayers)
                dict_games["maxplayers"].append(maxplayers)
                dict_games["minage"].append(minage)
                dict_games["playingtime"].append(playingtime)
                dict_games["suggested_players"].append(suggested_players)
                dict_games["suggested_age"].append(suggested_age)
                dict_games["language_dependence"].append(language_dep)
                dict_games["categories"].append(categories)
                dict_games["mechanics"].append(mechanics)
                dict_games["families"].append(families)

            else:
                print(f"⚠️ Erreur {response_game.status_code} pour {ID_game}")

        except Exception as e:
            print(f"⚠️ Exception pour {ID_game}: {e}")
    df_bgg_api = pd.DataFrame(dict_games)
    return df_bgg_api