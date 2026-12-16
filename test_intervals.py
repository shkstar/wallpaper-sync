"""Rotation units, legacy minute values and calendar edge cases."""
from datetime import datetime as date
import tempfile
import os
from unittest.mock import patch

with tempfile.TemporaryDirectory() as folder:
    os.environ["WALL_HOME"] = folder
    import sync as s

    assert s.rotation_interval() == (30, "minute")
    s.put("minutes",60)
    assert s.rotation_interval() == (1,"hour")
    anchor=date(2024,1,31,10,0)
    for now,index in [(date(2024,2,29,9,59),0),(date(2024,2,29,10),1),
                      (date(2024,3,30,10),1),(date(2024,3,31,10),2),
                      (date(2025,2,28,10),13)]:
        assert s.period_index(anchor,now,1,"month")==index
    assert s.period_index(anchor,date(2024,2,14,10),2,"week")==1
    assert s.period_index(anchor,date(2024,2,2,9),2,"day")==0
    assert s.period_index(anchor,date(2025,1,31,10),3,"month")==4
    with patch.object(s,"write_timer") as write:
        for name in ("minute","hour","day","week","month"):
            data=dict(rotation_count="2",rotation_unit=name,long=3840,short=2160)
            s.save_rotation(data)
            assert s.rotation_interval()==(2,name)
            s.save_rotation(data)
        assert write.call_count==5
        for field,value in [("rotation_count",0),("rotation_count","1.2"),("rotation_unit","year")]:
            try:
                s.save_rotation({**data,field:value})
                raise AssertionError("Invalid interval accepted")
            except ValueError:
                pass
        assert write.call_count==5
    s.put("rotation_anchor",anchor.isoformat())
    with patch.object(s,"datetime",wraps=date) as clock,patch.object(s,"rotate") as rotate:
        clock.now.return_value=date(2024,2,29,10)
        s.scheduled_rotation()
        assert not rotate.called
        clock.now.return_value=date(2024,3,31,10)
        s.scheduled_rotation()
        s.scheduled_rotation()
        rotate.assert_called_once()
    print("Rotation intervals passed")
