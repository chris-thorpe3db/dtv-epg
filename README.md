# DTV XMLTV guide

This GitHub Pages project converts DTV Davison's public Cablecast schedule to XMLTV.

1. Create an empty GitHub repository named `dtv-guide` and push these files with `master` as its default branch. A private repository requires a plan that supports GitHub Pages for private repositories, such as GitHub Pro.
2. Add the contents of this folder, including `.github/workflows/publish.yml`, to the repository root.
3. In the repository, open **Settings > Pages** and select **GitHub Actions** under Build and deployment > Source.
4. Open **Actions > Update DTV guide**, choose **Run workflow**, and wait for it to succeed. The first push may run before Pages is configured, so rerun it if needed.
5. Your guide URL is `https://USERNAME.github.io/dtv-guide/dtv-epg.xml`, replacing USERNAME with your GitHub login. If the repository has a different name, use that name instead.
6. Map XMLTV channel ID `dtv.davison.mi.us` to your DTV channel in the IPTV editor.

The workflow runs daily at 09:23 UTC (4:23 a.m. Eastern Standard Time or 5:23 a.m. Eastern Daylight Time), and can also be run manually. GitHub can delay scheduled runs. Public repositories can have scheduled workflows disabled after 60 days without repository activity. A failed update will leave the previously deployed guide in place; check the Actions logs if the guide stops updating.

The script uses Python's standard library and fetches seven dates of schedule data. Gaps between scheduled programmes are filled with `OFF-AIR` entries, including gaps overnight. It does not assume the station is off air before the first or after the final returned programme. The schedule data and its availability are controlled by Cablecast/DTV. The Pages output is public even if the repository is private. Private-repository Actions consume the account's included monthly compute and storage allowance.
