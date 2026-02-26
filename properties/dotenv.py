from dotenv import dotenv_values
import os
active_env= 'dev_client'
env_path=os.path.join(os.path.dirname(__file__), active_env,'.env')
config=dotenv_values(env_path)
