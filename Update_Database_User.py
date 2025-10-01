#%% 
import pandas as pd
import Modules as m


UserCollection = m.get_user_collection()
user_game_ids = m.parse_user_collection(UserCollection)
print(user_game_ids)


df_rank = pd.read_csv(r"data\boardgames_ranks.csv",sep=',')
df_rank= df_rank.set_index("id", drop=False)
df_rank.index.name = "id_index"

df_user_game = df_rank[df_rank['id'].isin(user_game_ids)]


df_database = pd.read_parquet("data/bgg_collection.parquet", engine="pyarrow")
df_database= df_database.set_index("id", drop=False)
df_database.index.name = "id_index"

# Check if the game is already known in the database
database_id = set(df_database['id'].to_list())
user_game_ids = set(user_game_ids)
ID_to_request = list(user_game_ids.difference(database_id))

# Request BGG API for unknown games
if len(ID_to_request)> 0 :
    print(f"request BGG API : {len(ID_to_request)} games")
    df_bgg_API = m.call_BGG_API(ID_to_request)

    # merge to get all requested data
    df_new_games = df_user_game.merge(df_bgg_API, on='id', how = 'right')

    # add new games in the database
    df_database = pd.concat([df_database,df_new_games])

df_database.to_parquet("data/bgg_collection.parquet", engine="pyarrow",index=False)
# %%
