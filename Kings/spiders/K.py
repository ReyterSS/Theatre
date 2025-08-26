import json
from typing import Iterable, Any
import re

import requests
import scrapy
from scrapy import Request
from datetime import datetime, timezone
import pytz


class KSpider(scrapy.Spider):
    name = "K"
    headers = {
        'accept': '*/*',
        'accept-language': 'ru,en-US;q=0.9,en;q=0.8,uk;q=0.7',
        'cache-control': 'no-cache',
        'content-type': 'application/json',
        'origin': 'https://www.kingstheatre.com',
        'pragma': 'no-cache',
        'priority': 'u=1, i',
        'referer': 'https://www.kingstheatre.com/',
        'sec-ch-ua': '"Not;A=Brand";v="99", "Google Chrome";v="139", "Chromium";v="139"',
        'sec-ch-ua-mobile': '?0',
        'sec-ch-ua-platform': '"Windows"',
        'sec-fetch-dest': 'empty',
        'sec-fetch-mode': 'cors',
        'sec-fetch-site': 'same-site',
        'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.0.0 Safari/537.36'
    }

    def start_requests(self):
        url = "https://catalogue-service.kingstheatre.com/graphql"
        payload = "{\"query\":\"query GetBrandEvents($locale: String!) {\\n  getBrandEvents(locale: $locale) {\\n    status {\\n      message\\n      code\\n      __typename\\n    }\\n    brand {\\n      slug\\n      currency\\n      name\\n      venues {\\n        slug\\n        name\\n        events {\\n          slug\\n          umbracoSlug\\n          firstPerformanceDate\\n          showCardImage\\n          title\\n          subTitle\\n          genre\\n          salesPeriod\\n          embargoDate\\n          forcePostponedOrCanceled\\n          specialEventType\\n          isSoldOut\\n          showCardImage\\n          pricingDescription\\n          access\\n          moreInfo {\\n            label\\n            url\\n            __typename\\n          }\\n          buyTickets {\\n            label\\n            url\\n            __typename\\n          }\\n          startTime\\n          doorsOpen\\n          onSaleDates {\\n            onSaleType\\n            onSaleDate\\n            description\\n            hideDateAndTime\\n            __typename\\n          }\\n          venue {\\n            slug\\n            name\\n            __typename\\n          }\\n          __typename\\n        }\\n        __typename\\n      }\\n      __typename\\n    }\\n    __typename\\n  }\\n}\",\"variables\":{\"locale\":\"en-US\"}}"
        yield Request(
            url = url,
            headers=self.headers,
            method='POST',
            body=payload,
            callback=self.parse
        )

    def parse(self, response):
        data = json.loads(response.text)
        data = data["data"]["getBrandEvents"]["brand"]["venues"][0]["events"]
        for i in data:
            umbracoSlug = str(i["umbracoSlug"])
            each_url = 'https://www.kingstheatre.com/events/' + umbracoSlug
            genre = i["genre"]
            image_url = i["showCardImage"]
            venue = i["venue"]["slug"]
            data_title = {
                'genre': genre,
                'image_url': image_url,
                'venue': venue,
                'slug': umbracoSlug,
            }
            yield response.follow(url=each_url, cb_kwargs={'data_title': data_title}, callback=self.parse_items, headers=self.headers)

    def get_time(self, event_datetime):
        try:
            date_str = event_datetime[0].strip()
            try:
                time_str = event_datetime[1].split('|')[0].strip()
            except:
                time_str = ''
            try:
                year = event_datetime[0].split(',')[2].strip()
            except:
                year = datetime.now().year
            dt_naive = datetime.strptime(f"{date_str} {year} {time_str}", "%A, %B %d %Y %I:%M %p")
            eastern = pytz.timezone("US/Eastern")
            dt_local = eastern.localize(dt_naive)
            dt_utc = dt_local.astimezone(pytz.utc)
            event_datetime = dt_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
        except:
            event_datetime = ''
        return event_datetime

    def get_tickets_data(self, slug, venue):
        try:
            url = "https://calendar-service.core.platform.atgtickets.com/"
            # payload = '{\"query\":\"query getShow($promoCode: String, $titleSlug: String, $venueSlug: String, $venueId: String, $combined: Boolean, $ruleSetting: RuleSetting, $sourceId: String, $ruleKey: String) {\\n  getShow(\\n    promoCode: $promoCode\\n    titleSlug: $titleSlug\\n    venueSlug: $venueSlug\\n    venueId: $venueId\\n    combined: $combined\\n    ruleSetting: $ruleSetting\\n    sourceId: $sourceId\\n    ruleKey: $ruleKey\\n  ) {\\n    show {\\n      images {\\n        vertical\\n        horizontal\\n      }\\n      isEmbargoed\\n      status\\n      images {\\n        vertical\\n        horizontal\\n      }\\n      performanceMode\\n      externalPurchaseLink\\n      dates {\\n        nextPerformanceDate\\n        lastPerformanceDate\\n        timeZone\\n      }\\n      performances {\\n        id\\n        dates {\\n          performanceDate\\n          onSaleDate\\n          memberOnSaleDate\\n        }\\n        performanceTimeDescription\\n        availabilityStatus\\n        isAccessiblePerformance\\n        accessibilityType\\n        purchaseFlowType\\n        ruleKey\\n        promoCode {\\n          ids\\n          promoType\\n          promoLocked\\n          accessCodes\\n        }\\n        price {\\n          minPrice\\n          minPriceFee\\n        }\\n        sectionAvailability {\\n          sectionName\\n          priceZoneId\\n          totalFaceValue\\n          contiguousSeats\\n          promoCodeIds\\n        }\\n      }\\n    }\\n    promoCode {\\n      ids\\n      promoType\\n      accessCodes\\n      singleUseCode\\n    }\\n    status {\\n      code\\n      message\\n    }\\n    singleUseError {\\n      status\\n      body {\\n        error\\n      }\\n    }\\n    isIsolatedCalendarRule\\n  }\\n}\\n\",\"variables\":{\"titleSlug\":\"'f'{slug}'"\",\"venueSlug\":\""f'{venue}'"\",\"combined\":false,\"ruleSetting\":{},\"sourceId\":\"AV_US_EAST\"}}"
            payload = '{\"query\":\"query getShow($promoCode: String, $titleSlug: String, $venueSlug: String, $venueId: String, $combined: Boolean, $ruleSetting: RuleSetting, $sourceId: String, $ruleKey: String) {\\n  getShow(\\n    promoCode: $promoCode\\n    titleSlug: $titleSlug\\n    venueSlug: $venueSlug\\n    venueId: $venueId\\n    combined: $combined\\n    ruleSetting: $ruleSetting\\n    sourceId: $sourceId\\n    ruleKey: $ruleKey\\n  ) {\\n    show {\\n      images {\\n        vertical\\n        horizontal\\n      }\\n      isEmbargoed\\n      status\\n      images {\\n        vertical\\n        horizontal\\n      }\\n      performanceMode\\n      externalPurchaseLink\\n      dates {\\n        nextPerformanceDate\\n        lastPerformanceDate\\n        timeZone\\n      }\\n      performances {\\n        id\\n        dates {\\n          performanceDate\\n          onSaleDate\\n          memberOnSaleDate\\n        }\\n        performanceTimeDescription\\n        availabilityStatus\\n        isAccessiblePerformance\\n        accessibilityType\\n        purchaseFlowType\\n        ruleKey\\n        promoCode {\\n          ids\\n          promoType\\n          promoLocked\\n          accessCodes\\n        }\\n        price {\\n          minPrice\\n          minPriceFee\\n        }\\n        sectionAvailability {\\n          sectionName\\n          priceZoneId\\n          totalFaceValue\\n          contiguousSeats\\n          promoCodeIds\\n        }\\n      }\\n    }\\n    promoCode {\\n      ids\\n      promoType\\n      accessCodes\\n      singleUseCode\\n    }\\n    status {\\n      code\\n      message\\n    }\\n    singleUseError {\\n      status\\n      body {\\n        error\\n      }\\n    }\\n    isIsolatedCalendarRule\\n  }\\n}\\n\",\"variables\":{\"titleSlug\":\"'f'{slug}'"\",\"venueSlug\":\""f'{venue}'"\",\"combined\":false,\"ruleSetting\":{},\"sourceId\":\"AV_US_EAST\"}}"
            r = requests.post(url=url, headers=self.headers, data=payload)
            data = json.loads(r.text)
            data = data["data"]["getShow"]["show"]["performances"][0]["id"]
            print(data)
            ticket_url = f'https://www.kingstheatre.com/events/{slug}/{venue}/{data}'
        except:
            ticket_url = ''
        return ticket_url
    def parse_items(self, response, data_title):
        title = response.xpath('//h1[contains(@*, "MuiTypography-root MuiTypography-titleLarge")]//text()').get() or ''
        category = ', '.join(data_title['genre'])
        image_url = data_title.get('image_url')
        performers = response.xpath('//h3[contains(text(), "PERFORMERS")]/../../../../following-sibling::div[1]/div/div/div')#.getall()
        all_performers = []
        for performer in performers:
            each_performer_title = performer.xpath('./div/div/h2/text()').get() or ''
            each_performer = {
                "name": each_performer_title,
                "is_primary": False,
                 "url": None
            }
            all_performers.append(each_performer)
        event_datetime = response.xpath('//*[contains(text(), "Doors open ")]/../../../div/div[2]//text()').getall() or ''
        event_datetime = self.get_time(event_datetime) or ''
        # event_datetime = datetime.strptime(event_datetime, "%Y-%m-%dT%H:%M:%SZ") or ''
        # print(event_datetime)
        # now_utc = datetime.utcnow()
        # now_utc = datetime.strptime(str(now_utc), "%Y-%m-%d %H:%M:%Z")
        # event_datetime = event_datetime.date() >= now_utc.date()
        # if event_datetime is True:
        #     print('True')
        slug = data_title.get('slug')
        venue = data_title.get('venue')
        tickets_data = self.get_tickets_data(slug, venue)
        start_datetime = str(response.text).split('onSaleDate')[-1][5:24] or ''
        timezone = str(response.text).split('timeZone')[1][5:].split('gtmID')[0][:-5]
        event_data = {
            "axs_ticketed_event": False,
            "marketplace": "PRIMARY",
            "Website": "https://www.kingstheatre.com/",  #Done
            "Source": "Other",
            "is_resale": False,
            "event_name": title, #Done
            "category": category, #Done
            "genre": None, #didn't find genre
            "image_url": image_url, #Done
            "event_url": response.url,
            "event_id": None, #didn't find exactly id
            "performers": all_performers,
                # {
                #     "name": None,
                #     "is_primary": None, #didn't find
                #     "url": None, #didn't find
                #     "artist_social": { #didn't find
                #         "spotify": "...",
                #         "instagram": "...",
                #         "twitter": "...",
                #         "youtube": "..."
                #     }
                # },
            "event_datetime_utc": event_datetime,
            "pre_sales": [],
            "on_sales": [
                {
                    "name": "Tickets",
                    "url": tickets_data,
                    "ticket_url": tickets_data,
                    "start_datetime_utc": start_datetime,
                    "end_datetime_utc": None,
                    "description": None
                }
            ],
            "other_offers": [
                {
                    "name": None,
                    "url": None,
                    "ticket_url": None,
                    "start_datetime_utc": None,
                    "end_datetime_utc": None,
                    "description": None
                }
            ],
            "price_details": {
                "price_range": None,
                "ticket_limit": None,
                "Sold_out": True
            },
            "is_postponed": False,
            "timezone": timezone,
            "venue": {
                "venue_obj_id": None,
                "name": 'Kings Theatre',
                "url": tickets_data,
                "country": "United States",
                "country_code": "US",
                "state_province": 'New York',
                "city": 'New York'
            }
        }
        yield event_data

