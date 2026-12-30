"""Exercise the embedded JS with an offline DOM stub and capture both downloads."""
import csv
import json
import subprocess
from pathlib import Path

def test_vendor_exports():
    page = Path(__file__).with_name('docs').joinpath('index.html').read_text(encoding='utf8')
    code = page.split('<script>')[1].split('</script>')[0]
    setup = """
const nodes = {};
global.document = {
  getElementById(id) {return nodes[id] ||= {addEventListener(k,fn){this[k]=fn}};},
  querySelectorAll(){return []}
};
global.setTimeout = ()=>0;
"""
    run = """
const downloads = {};
triggerDownload = (text,file)=>{downloads[file]=text;};
for (const key of ['vendorB','vendorA','vendorC']) {
  renderVendor(key);
  for(const tab of ['sheet','evals','json']) selectTab(tab);
  $('dlJsonBtn').click(); $('dlCsvBtn').click();
  console.log(JSON.stringify([downloads,$('kOk').textContent,$('kFlag').textContent,
    $('kReview').hidden,$('sheetBody').innerHTML.includes('pill review')]));
}
"""
    result = subprocess.run(['node','-'],input=setup+code+run,text=True,encoding='utf8',capture_output=True)
    assert result.returncode == 0, result.stderr
    outputs=result.stdout.splitlines()
    assert len(outputs)==3
    for pos,line in enumerate(outputs):
        files,ok,flag,hidden,badge=json.loads(line)
        payload=json.loads(files['validation_results.json'])
        data=list(csv.DictReader(files['validation_results.csv'].lstrip('\ufeff').splitlines()))
        records=payload['records']
        assert [r['Status'] for r in data]==[r['status'] for r in records]
        assert len(records)==5 and flag=='2' and int(ok)==(2 if pos==0 else 3)
        assert hidden==(pos!=0) and badge==(pos==0)
        if pos==0:
            assert payload['summary']['rows_review']==1 and payload['summary']['rows_ok']==2
            assert len(payload['exceptions'])==3 and payload['document']['unique_skus_valid']==2
            by_line={r['source_line']:r for r in records}
            assert by_line[4]['status']=='REVIEW' and by_line[8]['status']=='FLAGGED'
            assert by_line[4]['issue'] in files['validation_results.csv']
            assert any(x['ref'].startswith('Line 4 ') for x in payload['exceptions'])
