from abc import ABC
from superagi.tools.base_tool import BaseToolkit, BaseTool

from tools.bindiff_tool import BinCompareTool
from tools.dllgen_tool import DLLGenTool
from tools.dlltest_tool import DLLTestTool


class BinaryToolkit(BaseToolkit, ABC):
    name = "Binary Toolkit"
    description = (
        "Tools for binary/dll comparison, generation and testing (from user notebooks)"
    )

    def get_tools(self) -> list[BaseTool]:
        return [
            BinCompareTool(),
            DLLGenTool(),
            DLLTestTool(),
        ]

    def get_env_keys(self) -> list[str]:
        return []


# If run as a script, print example usage
if __name__ == "__main__":
    print(
        "This module provides SuperAGI tools: BinCompareTool, DLLGenTool, DLLTestTool."
    )
    print("Drop the file into a SuperAGI toolkit package and register the toolkit.")
