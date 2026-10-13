import os

from glob import glob

from setuptools import find_packages
from setuptools import setup


package_name = "robot_description"


setup(

    name=package_name,

    version="0.0.1",

    packages=find_packages(
        exclude=["test"]
    ),

    data_files=[

        # ----------------------------------------------------
        # Ament package index
        # ----------------------------------------------------

        (
            "share/ament_index/resource_index/packages",
            [
                "resource/" + package_name
            ]
        ),


        # ----------------------------------------------------
        # package.xml
        # ----------------------------------------------------

        (
            "share/" + package_name,
            [
                "package.xml"
            ]
        ),


        # ----------------------------------------------------
        # URDF / XACRO FILES
        # ----------------------------------------------------

        (
            os.path.join(
                "share",
                package_name,
                "urdf"
            ),

            glob(
                "urdf/*"
            )
        ),


        # ----------------------------------------------------
        # LAUNCH FILES
        # ----------------------------------------------------

        (
            os.path.join(
                "share",
                package_name,
                "launch"
            ),

            glob(
                "launch/*.launch.py"
            )
        ),


        # ----------------------------------------------------
        # RVIZ CONFIGURATION
        # ----------------------------------------------------

        (
            os.path.join(
                "share",
                package_name,
                "rviz"
            ),

            glob(
                "rviz/*"
            )
        ),


        # ----------------------------------------------------
        # CONFIGURATION
        # ----------------------------------------------------

        (
            os.path.join(
                "share",
                package_name,
                "config"
            ),

            glob(
                "config/*"
            )
        ),
    ],

    install_requires=[
        "setuptools"
    ],

    zip_safe=True,

    maintainer="mani",

    maintainer_email="mani@example.com",

    description=(
        "URDF, Xacro, TF and visualization description "
        "for the reliability-aware autonomous 6WD UGV"
    ),

    license="Apache-2.0",

    tests_require=[
        "pytest"
    ],

    entry_points={
        "console_scripts": []
    },
)