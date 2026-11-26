"""Format/consistency checks only. A successful parse never qualifies a vintage."""
import csv
import io
import json
import re
import zipfile
from datetime import date,datetime
from decimal import Decimal,InvalidOperation


def isin_ok(value):
    if not re.fullmatch(r'IN[A-Z0-9]{9}[0-9]',str(value)):return False
    digits=''.join(str(int(c,36)) if c.isalpha() else c for c in value)
    return sum(n if i%2==0 else (2*n//10+2*n%10) for i,n in enumerate(map(int,reversed(digits))))%10==0


def validate(body,meta):
    errors=[];count=0
    try:
        if meta['format']=='NSE_BHAV_ZIP':
            with zipfile.ZipFile(io.BytesIO(body)) as z:
                if len(z.infolist())!=1:raise ValueError('ZIP_SHAPE_OR_CRC')
                info=z.infolist()[0]
                if info.file_size>5000000 or '/' in info.filename or '\\' in info.filename:raise ValueError('ZIP_MEMBER_SCOPE')
                if z.testzip():raise ValueError('ZIP_SHAPE_OR_CRC')
                expected_name='cm'+date.fromisoformat(meta['embedded_date']).strftime('%d%b%Y').upper()+'bhav.csv'
                if info.filename!=expected_name or meta['kind']!='BARS':raise ValueError('ZIP_MEMBER_DATE_OR_KIND')
                reader=csv.DictReader(io.StringIO(z.read(info).decode('utf-8-sig')))
                if reader.fieldnames!=['SYMBOL','SERIES','OPEN','HIGH','LOW','CLOSE','LAST','PREVCLOSE','TOTTRDQTY','TOTTRDVAL','TIMESTAMP','TOTALTRADES','ISIN','']:raise ValueError('BHAV_HEADER_VERSION')
                rows=list(reader)
            expected=meta['embedded_date'];seen=set()
            for r in rows:
                key=(r['SYMBOL'],r['SERIES'])
                if key in seen:errors.append('DUPLICATE_SYMBOL_SERIES')
                seen.add(key)
                if datetime.strptime(r['TIMESTAMP'],'%d-%b-%Y').date().isoformat()!=expected:errors.append('BAR_DATE_MISMATCH')
                if r['SERIES']=='EQ':
                    if not isin_ok(r['ISIN']):errors.append('ISIN_CHECKSUM')
                    numbers(r['OPEN'],r['HIGH'],r['LOW'],r['CLOSE'],r['TOTTRDQTY'],r['TOTTRDVAL'])
            count=len(rows)
        elif meta['format']=='RESEARCH_JSON_V1':
            d=json.loads(body)
            if not isinstance(d,dict) or d.get('schema')!='RAMA_RESEARCH_SOURCE_V1' or d.get('kind')!=meta['kind']:raise ValueError('SOURCE_SCHEMA_OR_KIND')
            rows=d['records'];seen=set()
            if not isinstance(rows,list) or not rows:raise ValueError('NONEMPTY_RECORDS_REQUIRED')
            for r in rows:
                if not isinstance(r,dict):raise ValueError('MALFORMED_RECORD')
                kind=meta['kind']
                if kind=='MASTER':
                    key=(r['security_id'],r['valid_from']);date.fromisoformat(r['valid_from']);date.fromisoformat(r['listing_date'])
                    if not isin_ok(r['isin']):errors.append('ISIN_CHECKSUM')
                    if not r['symbol'] or not r['series'] or not r['instrument_type'] or r['status'] not in ['ACTIVE','SUSPENDED','DELISTED']:errors.append('IDENTITY_OR_STATUS_FIELDS')
                elif kind=='BARS':
                    key=(r['security_id'],r['session']);date.fromisoformat(r['session'])
                    if not isin_ok(r['isin']):errors.append('ISIN_CHECKSUM')
                    if r['volume_unit']!='SHARES' or r['turnover_unit']!='INR':errors.append('UNIT_CONFLICT')
                    numbers(*[r[k] for k in ['open','high','low','close','volume','turnover']])
                elif kind in ['ACTIONS','STATUS','EXIT']:
                    key=r['event_id'];date.fromisoformat(r['effective_date'])
                    if not r['security_id'] or not r['event_type']:errors.append('EVENT_IDENTITY')
                    if kind=='EXIT' and r.get('payoff_known') is True and r.get('cash_per_share') is None and not r.get('conversion'):errors.append('PAYOFF_CLAIM_WITHOUT_ENTITLEMENT')
                elif kind=='CALENDAR':
                    key=r['session'];date.fromisoformat(key)
                    for k in ['open','close']:
                        if datetime.fromisoformat(r[k]).tzinfo is None:errors.append('TIMEZONE_REQUIRED')
                else:raise ValueError('UNSUPPORTED_KIND')
                if key in seen:errors.append('DUPLICATE_SOURCE_KEY')
                seen.add(key)
            count=len(rows)
        else:raise ValueError('UNSUPPORTED_SOURCE_FORMAT')
    except (ValueError,KeyError,TypeError,InvalidOperation,zipfile.BadZipFile,UnicodeError,OverflowError) as ex:
        errors.append(str(ex) or type(ex).__name__)
    return dict(format_status='PASS' if not errors else 'REJECTED',record_count=count,errors=sorted(set(errors)),
        historical_or_prospective_qualification=False,complete_scope_independently_verified=False,
        note='Source syntax checks cannot authenticate complete scope, version availability, actions or permissions')


def numbers(o,h,l,c,v,t):
    o,h,l,c,v,t=map(lambda x:Decimal(str(x)),[o,h,l,c,v,t])
    if not all(x.is_finite() for x in [o,h,l,c,v,t]) or min(o,h,l,c)<=0:raise ValueError('INVALID_PRICE')
    if not l<=min(o,c)<=max(o,c)<=h:raise ValueError('OHLC_RANGE')
    if v<=0 or v!=v.to_integral_value() or t<0:raise ValueError('INVALID_ACTUAL_SHARES_OR_TURNOVER')
