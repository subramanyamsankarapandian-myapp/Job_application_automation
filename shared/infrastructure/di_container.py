class DIContainer:
    """
    Simple Dependency Injection container mapping string keys / types
    to concrete singleton instances or dynamic factory providers.
    """
    def __init__(self):
        self._providers = {}
        self._singletons = {}

    def register_singleton(self, key, instance):
        """Registers a pre-instantiated singleton instance."""
        self._singletons[key] = instance
        # Clean provider mapping to prevent conflicts
        if key in self._providers:
            del self._providers[key]

    def register_provider(self, key, provider_callable):
        """Registers a dynamic factory provider callable."""
        self._providers[key] = provider_callable
        # Clean singleton mapping to force dynamic resolution
        if key in self._singletons:
            del self._singletons[key]

    def resolve(self, key):
        """Resolves and returns the instance mapped to the key."""
        if key in self._singletons:
            return self._singletons[key]
            
        if key in self._providers:
            # Resolve dynamically and store as singleton for future queries
            instance = self._providers[key](self)
            self._singletons[key] = instance
            return instance
            
        raise ValueError(f"Dependency provider not registered for key: '{key}'")

    def has(self, key):
        """Checks if a key is registered."""
        return key in self._singletons or key in self._providers

    def reset(self):
        """Resets all registered providers and singletons."""
        self._providers.clear()
        self._singletons.clear()
