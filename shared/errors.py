class IntegrationError(Exception):

    def __init__(
        self,
        stage: str,
        code: str,
        message: str
    ):
        super().__init__(message)

        self.stage = stage
        self.code = code
        self.message = message

    def to_dict(self):
        return {
            "status": "failed",
            "failed_stage": self.stage,
            "error_code": self.code,
            "message": self.message
        }