#include <stdio.h>
int main()
{
	int a,b,c,num;
	for(c=1;c<=9;c++){
		for(b=0;b<=9;b++){
			for(a=0;a<=9;a++){
				num=c*100+b*10+a;
				if(num==a*a*a+b*b*b+c*c*c){
					printf("%d ",num);
				}
			}
		}
	}
	return 0;
}
