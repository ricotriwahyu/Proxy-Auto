# Proxy-Auto

[![Update proxies](https://github.com/ricotriwahyu/Proxy-Auto/actions/workflows/update.yml/badge.svg)](https://github.com/ricotriwahyu/Proxy-Auto/actions/workflows/update.yml)

GitHub Actions collects proxy lists from 12 public repositories **at 17 minutes past every hour** and saves the results to `main`. The workflow runs on GitHub even when your computer is off. Runs may start late when GitHub is busy.

## Downloads

| File | Contents |
| --- | --- |
| [live.txt](proxies/live.txt) | Proxies the provider checked within 60 minutes of collection, in `protocol://IP:port` format. |
| [corroborated.txt](proxies/corroborated.txt) | Subset of `live.txt` also listed by a second provider in a recent publication. The protocol, IP, and port must all match. |
| [HTTP](proxies/http.txt) · [HTTPS](proxies/https.txt) · [SOCKS4](proxies/socks4.txt) · [SOCKS5](proxies/socks5.txt) | Entries from `live.txt` grouped by protocol, in `IP:port` format. An empty file means no entries qualified. |
| [checks.csv](proxies/checks.csv) | The source and UTC check time for each live proxy. |
| [recent.txt](proxies/recent.txt) | Additional entries from providers that report validating their lists and published a commit in the last 60 minutes. The commit time does not tell you when each proxy was checked. |
| [stats.json](proxies/stats.json) | Collection time, unique counts, source errors, and publication times where available. |
| [Actions](https://github.com/ricotriwahyu/Proxy-Auto/actions/workflows/update.yml) | Open the latest successful run and download **proxies** under **Artifacts**. The ZIP includes all results, plus `downloads/all.txt` with every candidate. GitHub keeps it for three days. |

## What “live” means

The public lists use ProxyScrape’s `last_checked` timestamp for each address. The collector does not connect to public list entries. A second listing is supporting evidence, not a second connection test. Availability can change after a check. For a strict freshness limit, compare `checked_at` in `checks.csv` with the current UTC time.

If no individual checks meet the freshness limit, the workflow fails and keeps the previous results. Check `generated_at` in `stats.json` to see when the last successful update ran.

The collector skips unavailable files and rejects entries with credentials, nonpublic IPv4 addresses, unknown protocols, or invalid ports. It removes duplicates by protocol, IP address, and port. HTTP proxies that support CONNECT remain labeled HTTP because the connection to the proxy itself uses HTTP.

## Directly check your own proxy

To test one proxy you own or have permission to check, open [Actions secrets](https://github.com/ricotriwahyu/Proxy-Auto/settings/secrets/actions) and select **New repository secret**. Name it `PROXY_TO_CHECK` and enter `protocol://IP:port` using a public IPv4 address and `http`, `https`, `socks4`, or `socks5`. Credentials are not supported.

Each run uses curl to request `https://www.google.com/generate_204` through that proxy with certificate verification enabled and a 12-second limit. Only a successful HTTPS 204 response counts as live. The **Actions run summary** shows the UTC check time and either the elapsed time or the failure reason. A failure applies to that connection from the GitHub runner; it does not block list updates. The proxy address stays out of the committed results. Without the secret, GitHub skips the direct test.

## Sources

- **Individual check times:** [ProxyScrape](https://github.com/ProxyScrape/free-proxy-list).
- **Provider-validated lists with publication times:** [monosans](https://github.com/monosans/proxy-list), [IPLocate](https://github.com/iplocate/free-proxy-list), [Proxifly](https://github.com/proxifly/free-proxy-list), [OpenProxyList](https://github.com/roosterkid/openproxylist), [vakhov](https://github.com/vakhov/fresh-proxy-list).
- **Additional candidates:** [TheSpeedX](https://github.com/TheSpeedX/PROXY-List), [ALIILAPRO](https://github.com/ALIILAPRO/Proxy), [mmpx12](https://github.com/mmpx12/proxy-list), [hookzof](https://github.com/hookzof/socks5_list), [hideip.me](https://github.com/zloi-user/hideip.me), [sunny9577](https://github.com/sunny9577/proxy-scraper).

## Run manually

On GitHub, open **Actions / Update proxies / Run workflow** and select `main`. To run locally, use Python 3.11 or later. No additional packages are required.

```sh
python -m unittest -v
python collect.py
```

Edit `SOURCES` and `MAX_AGE` in [collect.py](collect.py) to change the source list and freshness limit. Edit [update.yml](.github/workflows/update.yml) to change the schedule.
