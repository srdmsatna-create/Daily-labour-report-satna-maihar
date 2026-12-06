#!/usr/bin/env python3
"""Refresh verified AS/SECURE-TS dates, then rebuild MIS CSV used by Yuktdhara."""
import sys

import update_as_geotag_before as detail
import update_mis_612_work_details as mis


def main():
    detail.main()
    mis.main()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("FAILED: verified sanction-date refresh was not published; previous data retained.", exc)
        sys.exit(1)
