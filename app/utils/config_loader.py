import yaml
import os

class ConfigLoader:
    _instance = None
    _config = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(ConfigLoader, cls).__new__(cls)
            cls._instance._load_config()
            cls._instance._override_with_env_vars()
        return cls._instance

    def _load_config(self):
        config_path = os.path.join(os.path.dirname(__file__), '..', 'config', 'config.yaml')
        with open(config_path, 'r') as f:
            self._config = yaml.safe_load(f)
    
    def _override_with_env_vars(self):
        """Override config values with environment variables"""
        # Database config overrides
        self._config['db']['host'] = os.environ.get('DB_HOST', self._config['db']['host'])
        self._config['db']['port'] = int(os.environ.get('DB_PORT', self._config['db']['port']))
        self._config['db']['user'] = os.environ.get('DB_USER', self._config['db']['user'])
        self._config['db']['password'] = os.environ.get('DB_PASSWORD', self._config['db']['password'])
        self._config['db']['database'] = os.environ.get('DB_DATABASE', self._config['db']['database'])
        
        # Redis config overrides
        self._config['redis']['host'] = os.environ.get('REDIS_HOST', self._config['redis']['host'])
        self._config['redis']['port'] = int(os.environ.get('REDIS_PORT', self._config['redis']['port']))

    def get(self, key, default=None):
        keys = key.split('.')
        value = self._config
        try:
            for k in keys:
                value = value[k]
            return value
        except (KeyError, TypeError):
            return default

    def get_all(self):
        return self._config
        
    def set(self, key, value):
        """Set a config value using dot notation"""
        keys = key.split('.')
        config = self._config
        
        # Navigate to the parent of the target key
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        
        # Set the value
        config[keys[-1]] = value
    
    def save(self):
        """Save the current config to the YAML file"""
        config_path = os.path.join(os.path.dirname(__file__), '..', 'config', 'config.yaml')
        with open(config_path, 'w') as f:
            yaml.safe_dump(self._config, f, default_flow_style=False, allow_unicode=True)

# Singleton instance
config = ConfigLoader()